import sys
from PIL import Image
B='assets/sprites/'; O=sys.argv[1]
o=lambda p:Image.open(p).convert('RGBA')
c=Image.new('RGBA',(170,66),(104,122,138,255))
c.alpha_composite(o(B+'player_luchador_idle.png').crop((0,0,24,52)),(2,13))
m=o(O+'/player_mitiko.png'); c.alpha_composite(m.crop((36,11,60,63)),(30,13)); c.alpha_composite(m.crop((36,74,60,126)),(56,13))
for i,n in enumerate(('player_hero.png','enemy.png')): c.alpha_composite(o(B+n).crop((24,0,74,63)),(76+i*42,2))
c.resize((1530,594),0).save(O+'/comparacion.png')
