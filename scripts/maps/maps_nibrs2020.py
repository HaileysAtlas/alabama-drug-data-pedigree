# Figure: 2019 drug arrest rate (Summary Reporting System) vs. 2020 NIBRS drug offense-record rate, county ranks.
exec(open('scripts/maps/stbase.py').read())
N = pd.read_csv('results/NIBRS2020_County.csv', dtype={'GEOID': str})
N['GEOID'] = N.GEOID.str.zfill(5)
co = co.merge(N[['GEOID', 'NIB_OFF_R100K']], on='GEOID', how='left')
C = pd.read_csv('results/NIBRS2020_Completeness_County.csv', dtype={'GEOID': str}); C['GEOID'] = C.GEOID.str.zfill(5)
co = co.merge(C[['GEOID', 'COMPLETENESS_2020']], on='GEOID', how='left')
INC = co.COMPLETENESS_2020 < 0.5  # 2020 records of any offense below half the 2022-2023 mean
BLUE = ['#08306B', '#2171B5', '#6BAED6', '#C6DBEF', '#F7FBFF']
PURP = ['#3F007D', '#6A51A3', '#9E9AC8', '#DADAEB', '#FCFBFD']
def classes(v):
    r = v.rank(ascending=False, method='first'); n = int(v.notna().sum())
    br = [(1, 10), (11, 20), (21, 30), (31, 45), (46, n)]
    k = pd.Series(np.nan, index=v.index)
    for i, (a, b) in enumerate(br): k[(r >= a) & (r <= b)] = i
    return k, r, br, n
fig, axs = plt.subplots(1, 2, figsize=(11.0, 8.2)); plt.subplots_adjust(wspace=0.03)
PAN = [('ARR_R100K', '(a) Drug arrests, 2019 (Summary Reporting System)', BLUE, 'No arrest data'),
       ('NIB_OFF_R100K', '(b) Drug offense records, 2020 (NIBRS)', PURP, 'No offense records')]
for ax, (col, ttl, pal, nolab) in zip(axs, PAN):
    base(ax)
    k, r, br, n = classes(co[col])
    for i, c_ in enumerate(pal): co[k == i].plot(ax=ax, color=c_, zorder=4)
    miss = co[co[col].isna()]
    miss.plot(ax=ax, facecolor='white', edgecolor='#8A8A8A', hatch='////', linewidth=0.3, zorder=4)
    outline(ax, lw=0.3, col='#9A9A9A')
    if col == 'NIB_OFF_R100K':
        co[INC & co[col].notna()].plot(ax=ax, facecolor='none', edgecolor='#4D4D4D', hatch='....', linewidth=0, zorder=5)
    top = co[r <= 10]; top.boundary.plot(ax=ax, color=ORANGE, linewidth=1.6, zorder=8)
    for t in top.itertuples():
        ax.text(t.LX, t.LY, f'{t.NAME}\n{int(r[t.Index])}', fontsize=6, ha='center', va='center', zorder=12, path_effects=HALO, linespacing=0.9)
    for t in miss.itertuples():
        ax.text(t.LX, t.LY, t.NAME, fontsize=6, ha='center', va='center', zorder=12, path_effects=HALO, fontweight='bold')
    ents = [patch(pal[i], f'{a}–{b} (n = {b - a + 1})') for i, (a, b) in enumerate(br)]
    ents += [patch('white', f'{nolab} (n = {len(miss)})', hatch='////')]
    if col == 'NIB_OFF_R100K': ents += [patch('white', f'2020 reporting < half of\n2022–2023 level (n = {int((INC & co[col].notna()).sum())})', hatch='....', ec='#4D4D4D')]
    ents += [Line2D([], [], color=ORANGE, lw=2.2, label='Top 10 in this panel')]
    legend(ax, 'Rank of rate per 100,000\n(1 = highest)', ents, fs=7)
    panel_title(ax, ttl); scale_north(ax)
print('missing a', co[co.ARR_R100K.isna()].NAME.tolist(), 'missing b', co[co.NIB_OFF_R100K.isna()].NAME.tolist())
ta = set(co[classes(co.ARR_R100K)[1] <= 10].NAME); tb = set(co[classes(co.NIB_OFF_R100K)[1] <= 10].NAME); print('top10 overlap', sorted(ta & tb), len(ta & tb))
save(fig, 'State_NIBRS2020_vs_Arrests2019.png')
