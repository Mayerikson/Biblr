import base64,glob,json,sys,time,urllib.request
Q='''Inspect this single film frame for generation errors. Look carefully at every head, arm, hand and leg.
Answer only JSON:
{"heads": number of human heads visible, "bodies": number of separate human bodies, "fused_or_extra_parts": true if any body is merged with another, or has an extra or missing head, arm or leg not explained by framing, "split_image": true if the picture is a collage or shows two different scenes side by side, "text_or_watermark": true or false, "description": "one short sentence"}'''
for f in sorted(glob.glob('lab/*.jpg')):
    t=time.time(); b={"model":sys.argv[1],"temperature":0,"reasoning_effort":"none","response_format":{"type":"json_object"},"messages":[{"role":"user","content":[{"type":"text","text":Q},{"type":"image_url","image_url":{"url":"data:image/jpeg;base64,"+base64.b64encode(open(f,'rb').read()).decode()}}]}]}
    try: a=json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:11434/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json'}),timeout=900))['choices'][0]['message']['content']
    except Exception as e: a=repr(e)
    print('EYE',f[4:-4],round(time.time()-t),' '.join(a.split()),flush=True)
