"""DEV=GPU puts Cycles on the graphics card (OptiX, then CUDA); without it the processor with THREADS threads, as before"""
import os,bpy
def setup(s):
    s.render.threads_mode='FIXED';s.render.threads=int(os.environ.get('THREADS','4'));s.cycles.device='CPU'
    if os.environ.get('DEV')!='GPU': return 'CPU'
    import addon_utils;addon_utils.enable('cycles');p=bpy.context.preferences.addons['cycles'].preferences
    for kind in('OPTIX','CUDA'):
        try: p.compute_device_type=kind
        except TypeError: continue
        p.get_devices();L=[d for d in p.devices if d.type==kind]
        for d in p.devices: d.use=d.type==kind
        if L: s.cycles.device='GPU';print('## device',kind,[d.name for d in L],flush=True);return kind
    raise SystemExit('DEV=GPU, but no card found')
