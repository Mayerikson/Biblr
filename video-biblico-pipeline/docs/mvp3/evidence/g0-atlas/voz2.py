import sherpa_onnx as S,numpy as np,soundfile as sf,glob
d=glob.glob('m/*supertonic*')[0]+'/'
c=S.OfflineTtsConfig(model=S.OfflineTtsModelConfig(supertonic=S.OfflineTtsSupertonicModelConfig(d+'duration_predictor.int8.onnx',d+'text_encoder.int8.onnx',d+'vector_estimator.int8.onnx',d+'vocoder.int8.onnx',d+'tts.json',d+'unicode_indexer.bin',d+'voice.bin'),num_threads=2))
T=S.OfflineTts(c);w='m/sherpa-onnx-whisper-small/small-'
R=S.OfflineRecognizer.from_whisper(w+'encoder.int8.onnx',w+'decoder.int8.onnx',w+'tokens.txt',language='pt',num_threads=2)
def asr(a,sr):
    s=R.create_stream();s.accept_waveform(sr,a);R.decode_stream(s);return s.result.text
def f0(a,sr):
    o=[]
    for i in range(0,len(a)-2048,1024):
        x=a[i:i+2048]*np.hanning(2048)
        if np.sqrt((x**2).mean())<.02:continue
        r=np.fft.irfft(np.abs(np.fft.rfft(x,4096))**2);lo,hi=sr//300,sr//65;k=lo+np.argmax(r[lo:hi])
        if r[k]>.45*r[0]:o.append(sr/k)
    return np.percentile(o,[10,50,90]).round() if o else None
def say(t,sid,sp=.95,steps=16):
    g=S.GenerationConfig();g.sid=sid;g.speed=sp;g.num_steps=steps;g.extra={'lang':'pt'};a=T.generate(t,g);return np.array(a.samples,np.float32),a.sample_rate
if __name__=='__main__':
    t="O mar, na frente. O exército do faraó, atrás. Moisés estende a mão, e um vento forte sopra a noite inteira. As águas se abrem. E o povo passa, em terra seca."
    print(T.num_speakers)
    for i in range(T.num_speakers):
        a,sr=say(t,i);sf.write(f'out/st{i}.wav',a,sr);print(i,round(len(a)/sr,2),f0(a,sr),asr(a,sr))
    a,sr=sf.read('out/vo.wav',dtype='float32');print('kokoro',f0(a,sr),asr(a,sr))
