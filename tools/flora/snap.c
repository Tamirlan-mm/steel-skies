// A small painter of triangles for baking plants: orthographic, alpha-cut textures, all layers at once.
// gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC snap.c -o snap.so -lm
#include <math.h>
#include <stdlib.h>
#include <string.h>
typedef struct { int w, h; const unsigned char *c, *n; } Tex;      // RGBA, normal RGB; row 0 = top of the picture

static inline float hash2(int x, int y, int s) {
	unsigned h = (unsigned)x * 374761393u + (unsigned)y * 668265263u + (unsigned)s * 2147483647u;
	h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16;
	return (h & 0xffffff) / 16777216.0f;
}
static void sample(const Tex *mips, int lod, float u, float v, const unsigned char *plane, int comp, float *out) {
	const Tex *t = &mips[lod]; const unsigned char *p = plane ? plane : t->c;
	float x = u * t->w - 0.5f, y = (1.0f - v) * t->h - 0.5f; int x0 = (int)floorf(x), y0 = (int)floorf(y); float fx = x - x0, fy = y - y0;
	for (int k = 0; k < comp; k++) out[k] = 0;
	for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
		int xx = x0 + i, yy = y0 + j; xx = xx < 0 ? 0 : xx >= t->w ? t->w - 1 : xx; yy = yy < 0 ? 0 : yy >= t->h ? t->h - 1 : yy;
		float w = (i ? fx : 1 - fx) * (j ? fy : 1 - fy); const unsigned char *q = p + (yy * t->w + xx) * comp;
		for (int k = 0; k < comp; k++) out[k] += w * q[k] / 255.0f;
	}
}
// repeat: the picture tiles (bark). own: how much of the vertex normal is mixed into the surface's own.
void paint(int W, int H, int nT, const float *P, const float *N, const float *UV, const float *C, const int *tri, const int *mat,
		int nM, const Tex *tex, const int *first, const int *levels, const int *repeat, const float *own, float cut, int seed,
		float *Z, float *oC, float *oN, float *oE) {
	// one worker per band of rows
	#pragma omp parallel for schedule(dynamic, 1)
	for (int band = 0; band < 32; band++) {
		int by0 = H * band / 32, by1 = H * (band + 1) / 32;
		for (int t = 0; t < nT; t++) {
			int a = tri[t * 3], b = tri[t * 3 + 1], c = tri[t * 3 + 2], m = mat[t];
			const float *pa = P + a * 3, *pb = P + b * 3, *pc = P + c * 3;
			float miny = fminf(pa[1], fminf(pb[1], pc[1])), maxy = fmaxf(pa[1], fmaxf(pb[1], pc[1]));
			if (maxy < by0 || miny > by1) continue;
			float minx = fminf(pa[0], fminf(pb[0], pc[0])), maxx = fmaxf(pa[0], fmaxf(pb[0], pc[0]));
			int x0 = (int)floorf(minx), x1 = (int)ceilf(maxx), y0 = (int)floorf(miny), y1 = (int)ceilf(maxy);
			if (x0 < 0) x0 = 0; if (x1 > W) x1 = W; if (y0 < by0) y0 = by0; if (y1 > by1) y1 = by1;
			float d = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pc[0] - pa[0]) * (pb[1] - pa[1]);
			if (fabsf(d) < 1e-9f) continue;
			float inv = 1.0f / d; int lod = 0; const Tex *mp = 0;
			float T[3] = {1, 0, 0}, B[3] = {0, 1, 0}, G[3];
			float e1[3] = {pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]}, e2[3] = {pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]};
			// y runs down on the picture: the normal's y is turned at the end
			G[0] = e1[1] * e2[2] - e1[2] * e2[1]; G[1] = e1[2] * e2[0] - e1[0] * e2[2]; G[2] = e1[0] * e2[1] - e1[1] * e2[0];
			float g = sqrtf(G[0] * G[0] + G[1] * G[1] + G[2] * G[2]); if (g < 1e-12f) continue; for (int k = 0; k < 3; k++) G[k] /= g;
			float mirror = 1;
			if (m >= 0) {
				mp = tex + first[m];
				float du1 = UV[b * 2] - UV[a * 2], dv1 = UV[b * 2 + 1] - UV[a * 2 + 1], du2 = UV[c * 2] - UV[a * 2], dv2 = UV[c * 2 + 1] - UV[a * 2 + 1];
				float dd = du1 * dv2 - du2 * dv1, area = fabsf(dd) * mp->w * mp->h / g;       // texels a point of the picture, seen square on
				lod = area > 1 ? (int)(0.5f * log2f(area) + 0.5f) : 0; if (lod >= levels[m]) lod = levels[m] - 1;
				if (fabsf(dd) > 1e-14f) {
					float r = 1.0f / dd;
					for (int k = 0; k < 3; k++) { T[k] = (e1[k] * dv2 - e2[k] * dv1) * r; B[k] = (e2[k] * du1 - e1[k] * du2) * r; }
					float l = sqrtf(T[0] * T[0] + T[1] * T[1] + T[2] * T[2]) + 1e-12f; for (int k = 0; k < 3; k++) T[k] /= l;
					l = sqrtf(B[0] * B[0] + B[1] * B[1] + B[2] * B[2]) + 1e-12f; for (int k = 0; k < 3; k++) B[k] /= l;
				}
				mirror = 1;
			}
			for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) {
				float px = x + 0.5f, py = y + 0.5f;
				float w1 = ((px - pa[0]) * (pc[1] - pa[1]) - (pc[0] - pa[0]) * (py - pa[1])) * inv;
				float w2 = ((pb[0] - pa[0]) * (py - pa[1]) - (px - pa[0]) * (pb[1] - pa[1])) * inv;
				float w0 = 1 - w1 - w2; if (w0 < 0 || w1 < 0 || w2 < 0) continue;
				float z = w0 * pa[2] + w1 * pb[2] + w2 * pc[2]; long i = (long)y * W + x; if (z <= Z[i]) continue;
				float col[4] = {1, 1, 1, 1}, nm[3] = {0.5f, 0.5f, 1};
				if (m >= 0) {
					float u = w0 * UV[a * 2] + w1 * UV[b * 2] + w2 * UV[c * 2], v = w0 * UV[a * 2 + 1] + w1 * UV[b * 2 + 1] + w2 * UV[c * 2 + 1];
					if (repeat[m]) { u -= floorf(u); v -= floorf(v); }
					sample(mp, lod, u, v, 0, 4, col);
					if (!repeat[m]) { float th = lod > 0 ? cut * 0.35f + 0.65f * hash2(x, y, seed + t) : cut; if (col[3] < th) continue; }
					if (oN && mp[lod].n) sample(mp, lod, u, v, mp[lod].n, 3, nm);
				}
				Z[i] = z;
				if (oC) for (int k = 0; k < 3; k++) oC[i * 4 + k] = col[k] * (w0 * C[a * 4 + k] + w1 * C[b * 4 + k] + w2 * C[c * 4 + k]);
				if (oC) oC[i * 4 + 3] = 1;
				if (oE) oE[i] = w0 * C[a * 4 + 3] + w1 * C[b * 4 + 3] + w2 * C[c * 4 + 3];
				if (oN) {
					float n0[3]; for (int k = 0; k < 3; k++) n0[k] = w0 * N[a * 3 + k] + w1 * N[b * 3 + k] + w2 * N[c * 3 + k];
					float nx = nm[0] * 2 - 1, ny = nm[1] * 2 - 1, nz = nm[2] * 2 - 1; nz = sqrtf(fmaxf(0.02f, 1 - nx * nx - ny * ny));
					float q[3], base[3]; float mix = m >= 0 ? own[m] : 1;
					// the side of the face that looks at the eye
					float s = G[2] < 0 ? -1 : 1; float dv = n0[0] * G[0] * s + n0[1] * G[1] * s + n0[2] * G[2] * s;
					for (int k = 0; k < 3; k++) base[k] = m >= 0 ? G[k] * s : (dv < 0 ? -n0[k] : n0[k]);
					if (m >= 0 && repeat[m]) for (int k = 0; k < 3; k++) base[k] = n0[k];
					for (int k = 0; k < 3; k++) q[k] = m >= 0 ? T[k] * nx + B[k] * ny + base[k] * nz : base[k];
					float l = sqrtf(q[0] * q[0] + q[1] * q[1] + q[2] * q[2]) + 1e-9f;
					if (m >= 0 && !repeat[m]) for (int k = 0; k < 3; k++) q[k] = q[k] / l * (1 - mix) + n0[k] * mix;
					l = sqrtf(q[0] * q[0] + q[1] * q[1] + q[2] * q[2]) + 1e-9f;
					oN[i * 3] = q[0] / l; oN[i * 3 + 1] = -q[1] / l; oN[i * 3 + 2] = q[2] / l;
				}
			}
		}
	}
	(void)seed;
}
// How deep a point lies behind the depth picture: 1 where it sees that way out, softened over `soft`.
void see(int W, int H, const float *Z, int n, const float *Q, float bias, float soft, float weight, float *out) {
	#pragma omp parallel for
	for (int i = 0; i < n; i++) {
		int x = (int)Q[i * 3], y = (int)Q[i * 3 + 1]; float s = 0; int k = 0;
		for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
			int xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= W || yy >= H) { s += 1; k++; continue; }
			float d = Z[(long)yy * W + xx] - Q[i * 3 + 2] - bias; s += d <= 0 ? 1 : expf(-d / soft); k++;
		}
		out[i] += weight * s / k;
	}
}
