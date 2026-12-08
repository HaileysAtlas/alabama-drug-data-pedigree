# Figure: pedigree-weighted composite indicator (rank) and county confidence (share of possible evidence observed), Alabama 2019.
exec(open('scripts/maps/stbase.py').read())
B = pd.read_csv('results/Composite_Indicator_County.csv', dtype={'GEOID': str}); B['GEOID'] = B.GEOID.str.zfill(5)
co = co.merge(B[['GEOID', 'RR', 'RANK', 'CONFIDENCE', 'N_SOURCES']], on='GEOID', how='left')
RED = ['#67000D', '#CB181D', '#FB6A4A', '#FCBBA1', '#FFF5F0']
GRN = ['#F7FCF5', '#C7E9C0', '#74C476', '#238B45', '#00441B']
fig, axs = plt.subplots(1, 2, figsize=(11.0, 8.2)); plt.subplots_adjust(wspace=0.03)
# (a) composite indicator rank
ax = axs[0]; base(ax)
br = [(1, 10), (11, 20), (21, 30), (31, 45), (46, 67)]
for i, (a, b) in enumerate(br): co[(co.RANK >= a) & (co.RANK <= b)].plot(ax=ax, color=RED[i], zorder=4)
outline(ax, lw=0.3, col='#9A9A9A')
top = co[co.RANK <= 10]; top.boundary.plot(ax=ax, color=ORANGE, linewidth=1.6, zorder=8)
for t in top.itertuples(): ax.text(t.LX, t.LY, f'{t.NAME}\n{int(t.RANK)}', fontsize=6, ha='center', va='center', zorder=12, path_effects=HALO, linespacing=0.9)
legend(ax, 'Rank of composite indicator\n(1 = highest)', [patch(RED[i], f'{a}–{b} (n = {b - a + 1})') for i, (a, b) in enumerate(br)] +
       [Line2D([], [], color=ORANGE, lw=2.2, label='Top 10')], fs=7)
panel_title(ax, '(a) Pedigree-weighted composite indicator, 2019'); scale_north(ax)
# (b) confidence
ax = axs[1]; base(ax)
cb = [(0, 0.4, '< 0.40'), (0.4, 0.5, '0.40–0.49'), (0.5, 0.7, '0.50–0.69'), (0.7, 0.999, '0.70–0.99'), (0.999, 1.01, '1.00 (all seven sources)')]
for i, (a, b, l) in enumerate(cb): co[(co.CONFIDENCE >= a) & (co.CONFIDENCE < b)].plot(ax=ax, color=GRN[i], zorder=4)
outline(ax, lw=0.3, col='#9A9A9A')
low = co[co.CONFIDENCE < 0.5]
for t in low.itertuples(): ax.text(t.LX, t.LY, t.NAME, fontsize=5.6, ha='center', va='center', zorder=12, path_effects=HALO)
legend(ax, 'Confidence: share of possible\npedigree weight observed', [patch(GRN[i], f'{l} (n = {int(((co.CONFIDENCE >= a) & (co.CONFIDENCE < b)).sum())})') for i, (a, b, l) in enumerate(cb)], fs=7)
panel_title(ax, '(b) Confidence of the composite indicator'); scale_north(ax)
save(fig, 'State_Composite_Indicator_Confidence.png')
