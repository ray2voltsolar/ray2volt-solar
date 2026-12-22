"""images/cta-art.svg: the house scene, cropped for the closing panel."""
import os
from iso import *
from scenes import house

s = Scene('cta')
s.island(13, 11)
house(s, 2.2, 1.6, True)
s.tree(11.4, 4.4, .95); s.tree(1.4, 9.4, .8); s.car(9.6, 7.4, GOLD, 'y'); s.bush(6.7, 8.9, .5)
s.person(4.6, 9.2, shirt=GOLD, helmet=None); s.person(5.3, 9.8, shirt=CORAL, helmet=None, s=.72)
s.flush()
s.flow([(7.8, 5.0, 6.0), (8.7, 5.0, 5.4), (8.7, 5.0, 2.2)], GOLD)
s.badge(4.4, 2.8, 7.0, 'sun', AMBER)
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'images', 'cta-art.svg'), 'w').write(s.svg())
