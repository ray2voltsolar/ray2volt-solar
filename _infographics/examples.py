"""Builds scratchpads/examples.html (git-ignored): one of every infographic, for reference."""
import os
from kit import Kit

k = Kit('../')
A = []


def ex(name, h):
    A.append('<section class="section"><div class="container"><p class="kicker">%s</p>%s</div></section>' % (name, h))


ex('stats', k.stats([('home', '1,000+', 'Installations across Andhra Pradesh'), ('bolt', '10 MW+', 'Solar capacity deployed'), ('shield', '30 yrs', 'Panel performance warranty'), ('wrench', '5 yrs', 'Free service', 'violet')]))
ex('steps', k.fig(k.steps([('search', 'Power audit', 'We read your bills and check the roof.', 'Free'), ('pen', 'Design', 'Size, cost and savings in writing.'), ('doc', 'Approvals', 'DISCOM and subsidy paperwork.', '7 to 15 working days'), ('wrench', 'After-sales', 'Five years of free service.')]), 'How a project runs', 'One team from the first visit'))
ex('tiles', k.tiles([('sun', 'Daytime load', 'Machines run while the sun is up.'), ('roof', 'Big roof', 'Large unshaded sheds.'), ('percent', 'Tax benefit', '40% depreciation.'), ('fuel', 'Less diesel', 'The generator runs less.')]) + '<br>' + k.tiles([('sun', 'Filled', 'With is-fill'), ('roof', 'Big roof', ''), ('percent', 'Tax', ''), ('fuel', 'Diesel', '')], cls='is-fill'))
ex('bars / ranges', '<div class="ig-grid">' + k.fig(k.bars([('1 kW', 30, '₹30,000', 'sun'), ('2 kW', 60, '₹60,000', 'sun'), ('3 kW and above', 78, '₹78,000', 'green')]), 'Subsidy by system size') + k.fig(k.ranges([('Panels, output', 0, 30, '30 years', 'sun'), ('Panels, product', 0, 12, '12 years', 'sky'), ('Battery', 0, 10, '10 years', 'green'), ('Payback', 3, 5, '3 to 5 years', 'violet')], 30, [(0, '0'), (10, '10'), (20, '20'), (30, '30 yrs')]), 'What is covered, and for how long') + '</div>')
ex('stack / donut / gauge / picto', '<div class="ig-grid">' + k.fig(k.stack([('Energy charges', 88, 'sun'), ('Fixed and demand', 12, 'navy')]), 'Where the bill goes') + k.fig(k.donut([('Electricity', 65, 'sky', '60-70%'), ('Everything else', 35, 'grey', '30-40%')], '60-70%', 'is power'), 'Cold store running cost') + k.fig(k.gauge(40, 100, '40%', 'depreciation a year on written-down value'), 'Gauge') + k.fig(k.picto(3, 10, 'panel', '3 of 10 panels are shaded'), 'Picto') + '</div>')
ex('columns / lines', k.fig(k.columns([('1 kW', 30, '₹30k', 'sun'), ('2 kW', 60, '₹60k', 'sun'), ('3 kW', [(60, 'sun', 'First 2 kW'), (18, 'green', 'Third kW')], '₹78k'), ('5 kW', 78, '₹78k', 'sun')], 'Subsidy by size'), 'Columns') + k.fig(k.lines([('Output', [(0, 100), (10, 95), (20, 91), (30, 87)], 'sun', 'area'), ('Tariff', [(0, 50), (30, 110)], 'sky', 'dash')], 'Two lines', [(0, 'Year 0'), (10, '10'), (20, '20'), (30, '30')], [(0, '0'), (50, '50'), (100, '100%')], marks=[(30, 87, '87% at year 30')], bands=[(10, 15, 'inverter', 'coral')]), 'Lines'))
L = [.25] * 6 + [.3, .5, .8, .95, .95, .9, .75, .92, .95, .95, .9, .75, .5, .4, .35, .3, .28, .25, .25]
ex('daycurve', k.fig(k.daycurve(L, .85), 'A factory day', 'Illustrative shape'))
ex('versus / tree', k.fig(k.versus(dict(icon='sun', title='On-grid', c='sun', big='Lowest cost', text='Panels, inverter, net meter', good=['Exports spare units'], bad=['Off in a power cut']), dict(icon='battery', title='Hybrid', c='green', big='Backup', good=['Essentials stay on'], bad=['Costs more'])), 'Two systems') + k.fig(k.tree('Do you have frequent power cuts?', ('Yes', 'Hybrid', 'Keeps essential loads on.'), ('No', 'On-grid', 'Costs less and pays back sooner.')), 'Decide'))
ex('flow / formula', k.fig(k.flow([('sun', 'Panels', 'make DC', 'sun'), 'DC', ('inverter', 'Inverter', 'makes AC', 'coral'), 'AC', ('home', 'Home', 'uses it first', 'navy'), 'spare units', ('grid', 'Grid', 'credits the rest', 'sky')]), 'Flow') + k.fig(k.formula([('rupee', '₹95', 'per litre', 'coral'), '÷', ('fuel', '3.5', 'units per litre', 'navy'), '=', ('bolt', '₹27', 'per unit', 'red')]), 'Formula'))
ex('matrix / layers', k.fig(k.matrix(['', ('rupee', 'Own funds'), ('bank', 'Loan'), ('swap', 'RESCO')], [('Who owns it', 'You', 'You', 'Developer'), ('Depreciation', True, True, False)]), 'Matrix') + k.fig(k.layers([('Glass', 'Tempered, lets light in', 'sky'), ('Cells', 'Make the current', 'navy'), ('Backsheet', 'Keeps water out', 'grey')]), 'Layers'))
ex('scene / callouts', '<div class="ig-grid">' + k.fig(k.scene('home', 'A home with rooftop solar', [(20, 16, '3 kW', 'about 240-300 sq ft', 'sun')]), 'Scene with a pin') + k.fig(k.callouts('panel', 'A panel in layers', [(50, 12, 'Frame', 'Aluminium'), (70, 40, 'Cells', 'Silicon')]), 'Callouts') + '</div>')
ex('map', '<div class="ig-grid">' + k.fig(k.map(['Sri City'], only=('Srikalahasti', 'Tirupati', 'Puttur', 'Nagari', 'Renigunta', 'Yerpedu', 'Satyavedu', 'Sri City', 'Tada', 'Sullurupeta', 'Naidupeta')), 'Local map') + k.fig(k.map(), 'All towns') + '</div>')
H = '<!DOCTYPE html><html lang="en" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Infographic kit</title>%s</head><body><main>%s</main><script src="../script.js" defer></script></body></html>' % (''.join('<link rel="stylesheet" href="../%s.css">' % c for c in ('styles', 'pages', 'theme', 'visual')), ''.join(A))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scratchpads')
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'examples.html'), 'w').write(H)
