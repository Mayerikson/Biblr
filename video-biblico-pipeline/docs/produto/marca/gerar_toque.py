"""Recria o toque do canal, aprovado pelo Founder em 31/12/2026. Síntese própria, sem som de terceiros.

    python gerar_toque.py   (precisa do numpy; grava toque-turma-do-polvo.wav na pasta atual)
"""
import wave

import numpy as np

sr=48000; n=int(sr*1.6); x=np.zeros(n)
# marimba sintetica: do-mi-sol-do, a ultima com bolha subindo
for t0,f,a in [(0,523.25,.7),(.14,659.25,.7),(.28,783.99,.75),(.50,1046.5,1)]:
    t=np.arange(n-int(t0*sr))/sr; atk=np.minimum(t/.004,1)
    s=np.sin(2*np.pi*f*t)*np.exp(-t*5)+.35*np.sin(2*np.pi*f*3.93*t)*np.exp(-t*16)+.12*np.sin(2*np.pi*f*.5*t)*np.exp(-t*5)
    x[int(t0*sr):]+=a*atk*s
for t0,f0 in [(.72,500),(.84,680)]:
    t=np.arange(int(.09*sr))/sr; i=int(t0*sr)
    x[i:i+len(t)]+=.3*np.sin(2*np.pi*(f0*t+f0*5*t*t))*np.sin(np.pi*t/.09)
x*=np.minimum(1,(n-np.arange(n))/(sr*.2)); x*=10**(-6/20)/abs(x).max()
w=wave.open('toque-turma-do-polvo.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x*32767).astype('<i2').tobytes()); w.close()
print(n/sr,'s pico',round(20*np.log10(abs(x).max()),1))
