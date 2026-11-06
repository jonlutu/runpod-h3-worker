#!/usr/bin/env python3
"""Make an H3 video on the Runpod serverless endpoint and download it from the network volume.
usage: h3serverless.py IMAGE.png PROMPT_FILE OUT.mp4 [--w 768 --h 1344 --len 124 --seed 1 --realism 0]"""
import argparse,base64,json,os,subprocess,sys,time
import boto3
EP=os.environ.get('H3_ENDPOINT','57bm0t86mqmvqg'); VOL='rn6pk5ruav'; DC='us-ca-2'
K=open(os.path.expanduser('~/.config/jlab/runpod.key')).read().strip()
a=argparse.ArgumentParser(); a.add_argument('image'); a.add_argument('prompt'); a.add_argument('out')
a.add_argument('--w',type=int,default=768); a.add_argument('--h',type=int,default=1344); a.add_argument('--len',type=int,default=124)
a.add_argument('--seed',type=int,default=1); a.add_argument('--realism',type=float,default=0.0); x=a.parse_args()
prompt=open(x.prompt).read().strip() if os.path.exists(x.prompt) else x.prompt
model='real' if x.realism>0 else 'lora'
g={'unet':('UNETLoader',{'unet_name':'minimax_h3_fl2va_bf16.safetensors','weight_dtype':'default'}),
 'lora':('LoraLoaderModelOnly',{'model':['unet',0],'lora_name':'minimax_h3_fl2v_turbo_4step_v1.0_768p_comfyui_bf16.safetensors','strength_model':1.0}),
 'real':('LoraLoaderModelOnly',{'model':['lora',0],'lora_name':'h3_realism_people.safetensors','strength_model':x.realism or 0.0}),
 'clip':('CLIPLoader',{'clip_name':'qwen3vl_32b_minimax_h3_int8_convrot.safetensors','type':'minimax','device':'default'}),
 'vae':('VAELoader',{'vae_name':'minimax_h3_video_vae_fp16.safetensors'}),'avae':('VAELoader',{'vae_name':'minimax_h3_audio_vae_fp32.safetensors'}),
 'img':('LoadImage',{'image':'first.png'}),
 'i2v':('MiniMaxH3ImageToVideo',{'clip':['clip',0],'vae':['vae',0],'prompt':prompt,'width':x.w,'height':x.h,'length':x.len,'first_frame':['img',0]}),
 'guide':('BasicGuider',{'model':[model,0],'conditioning':['i2v',0]}),'samp':('KSamplerSelect',{'sampler_name':'res_multistep'}),
 'sch':('BasicScheduler',{'model':[model,0],'scheduler':'simple','steps':4,'denoise':1.0}),'noise':('RandomNoise',{'noise_seed':x.seed}),
 'k':('SamplerCustomAdvanced',{'noise':['noise',0],'guider':['guide',0],'sampler':['samp',0],'sigmas':['sch',0],'latent_image':['i2v',1]}),
 'dec':('VAEDecode',{'samples':['k',0],'vae':['vae',0]}),'adec':('VAEDecodeAudio',{'samples':['k',0],'vae':['avae',0]}),
 'mk':('CreateVideo',{'images':['dec',0],'audio':['adec',0],'fps':24.0}),'save':('SaveVideo',{'video':['mk',0],'filename_prefix':'h3','format':'auto','codec':'auto'})}
if model=='lora': del g['real']
wf={k:{'class_type':v[0],'inputs':v[1]} for k,v in g.items()}
img=base64.b64encode(open(x.image,'rb').read()).decode()
def curl(method,url,body=None):
    cmd=['curl','-s','-m','60','-X',method,url,'-H','Authorization: Bearer '+K,'-H','Content-Type: application/json']
    if body is not None: cmd+=['-d','@-']
    r=subprocess.run(cmd,input=json.dumps(body) if body is not None else None,capture_output=True,text=True)
    return json.loads(r.stdout or '{}')
t0=time.time(); job=curl('POST',f'https://api.runpod.ai/v2/{EP}/run',{'input':{'workflow':wf,'images':[{'name':'first.png','image':img}]}})
jid=job.get('id'); print('job',jid,job.get('status'),flush=True)
if not jid: print(job); sys.exit(2)
last=None
while True:
    time.sleep(10); s=curl('GET',f'https://api.runpod.ai/v2/{EP}/status/{jid}')
    st=s.get('status')
    if st!=last: print(round(time.time()-t0),'s',st,flush=True); last=st
    if st in ('COMPLETED','FAILED','CANCELLED','TIMED_OUT'): break
print('delay ms',s.get('delayTime'),'exec ms',s.get('executionTime'))
if st!='COMPLETED': print(json.dumps(s)[:1500]); sys.exit(3)
out=s.get('output') or {}; vids=[o for o in (out.get('images') or []) if o.get('type')=='volume_path']
if not vids: print(json.dumps(out)[:800]); sys.exit(4)
env=dict(l.strip().split('=',1) for l in open(os.path.expanduser('~/.config/jlab/runpod-s3.env')) if '=' in l)
s3=boto3.client('s3',region_name=DC.upper(),endpoint_url=f'https://s3api-{DC}.runpod.io',aws_access_key_id=env['AWS_ACCESS_KEY_ID'],aws_secret_access_key=env['AWS_SECRET_ACCESS_KEY'])
s3.download_file(VOL,vids[0]['data'],x.out); print('downloaded',x.out,os.path.getsize(x.out),'total s',round(time.time()-t0))
