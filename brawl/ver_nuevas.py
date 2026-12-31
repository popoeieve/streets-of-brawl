import sys
from PIL import Image
O=sys.argv[1]
a=Image.open(O+'/player_mitiko.png');b=Image.open('assets/sprites/player_mitiko.png');print(a.size,'filas previas iguales',a.crop((0,0,384,315)).tobytes()==b.crop((0,0,384,315)).tobytes())
v=Image.new('RGBA',(384,189),(104,122,138,255));v.alpha_composite(a.crop((0,315,384,504)));v.resize((1536,756),0).save(O+'/nuevas.png')
