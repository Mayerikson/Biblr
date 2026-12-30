set -e
cd saida; mkdir ../c
while read o n a d; do f=$(ls $n.*); ffmpeg -v error -y -ss $a -t $d -i $f -an -vf "scale='min(2560,iw)':-2" -c:v libx264 -crf 14 -preset fast -pix_fmt yuv420p ../c/$o.mp4 </dev/null; done <<'L'
00 048 42.5 9
01 132 52.8 7
02 176 67.5 7
03 132 153.7 5
04 046 1.5 8
05 156 41.5 7
06 061 20.4 7
07 031 35 8
08 087 27.0 9
L
rm -f *; mv ../c/*.mp4 .
