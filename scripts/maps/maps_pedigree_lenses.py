# Figure: three pedigree-weighted demand surfaces (health/harm, enforcement, overall prevalence), rank and confidence, Alabama 2019.
exec(open('scripts/maps/stbase.py').read())
B = pd.read_csv('results/Pedigree_Lens_County.csv', dtype={'GEOID': str}); B['GEOID'] = B.GEOID.str.zfill(5)
co = co.merge(B.drop(columns=['COUNTY', 'POP2019']), on='GEOID', how='left')
PAL = {'HEALTH': ['#00441B', '#238B45', '#74C476', '#C7E9C0', '#F7FCF5'],
       'ENFORCEMENT': ['#08306B', '#2171B5', '#6BAED6', '#C6DBEF', '#F7FBFF'],
       'PREVALENCE': ['#3F007D', '#6A51A3', '#9E9AC8', '#DADAEB', '#FCFBFD']}
GRY = ['#FFFFFF', '#D9D9D9', '#A6A6A6', '#6E6E6E', '#2B2B2B']
TT = {'HEALTH': 'Health and harm (drug use)', 'ENFORCEMENT': 'Law enforcement (drug activity)', 'PREVALENCE': 'Overall drug prevalence'}
fig, axs = plt.subplots(2, 3, figsize=(15.5, 15.0)); plt.subplots_adjust(wspace=0.03, hspace=0.06)
br = [(1, 10), (11, 20), (21, 30), (31, 45), (46, 67)]
cb = [(0, 0.4, '< 0.40'), (0.4, 0.5, '0.40–0.49'), (0.5, 0.7, '0.50–0.69'), (0.7, 0.999, '0.70–0.99'), (0.999, 1.01, '1.00 (every source)')]
for j, (k, lab) in enumerate(zip(TT, 'abc')):
    ax = axs[0, j]; base(ax); R = co[f'{k}_RANK']
    for i, (a, b) in enumerate(br): co[(R >= a) & (R <= b)].plot(ax=ax, color=PAL[k][i], zorder=4)
    outline(ax, lw=0.3, col='#9A9A9A')
    top = co[R <= 10]; top.boundary.plot(ax=ax, color=ORANGE, linewidth=1.6, zorder=8)
    for t in top.itertuples(): ax.text(t.LX, t.LY, f'{t.NAME}\n{int(getattr(t, k + "_RANK"))}', fontsize=6, ha='center', va='center', zorder=12, path_effects=HALO, linespacing=0.9)
    legend(ax, 'Rank of pedigree score\n(1 = highest)', [patch(PAL[k][i], f'{a}–{b} (n = {b - a + 1})') for i, (a, b) in enumerate(br)] +
           [Line2D([], [], color=ORANGE, lw=2.2, label='Top 10')], fs=7)
    panel_title(ax, f'({lab}) {TT[k]}'); scale_north(ax)
    ax = axs[1, j]; base(ax); C = co[f'{k}_CONF']
    for i, (a, b, l) in enumerate(cb): co[(C >= a) & (C < b)].plot(ax=ax, color=GRY[i], zorder=4)
    outline(ax, lw=0.3, col='#9A9A9A')
    legend(ax, 'Confidence: share of possible\npedigree weight observed', [patch(GRY[i], f'{l} (n = {int(((C >= a) & (C < b)).sum())})') for i, (a, b, l) in enumerate(cb)], fs=7)
    panel_title(ax, f'({"def"[j]}) Confidence, {TT[k].split(" (")[0].lower()}'); scale_north(ax)
save(fig, 'State_Pedigree_Lenses.png')
