exec(open('scripts/maps/stbase.py').read())
U2 = U
od = pd.read_csv('results/Alabama_County_OD_DriveTime.csv')
g = co.GEOID.astype(int).tolist(); ix = {v: i for i, v in enumerate(g)}; n = 67
M = np.full((n, n), np.nan)
for o, d, t in od[['Origin_GEOID', 'Dest_GEOID', 'Total_Minutes']].itertuples(index=False):
    if o in ix and d in ix: M[ix[o], ix[d]] = t
np.fill_diagonal(M, 0.0)
if np.isnan(M).any(): M = np.fmin(M, M.T)
R = pd.read_excel('results/State_Lens_Allocation_Results.xlsx', 'MCLP')
R = R[(R['Demand form'] == 'count') & (R.Suppressed == 'zero') & (R['T (min)'] == 45) & (R.p == 7)]
tf = pd.read_excel('data/facilities/Alabama_2019_NSSATS_and_Task_Force_Divisions.xlsx', 'ADETF divisions by county')
co['DIV'] = co.NAME.map(dict(zip(tf.County.str.strip(), tf['Regional division'].str.strip())))
assert co.DIV.notna().all()
div = co[['DIV', 'geometry']].dissolve('DIV').reset_index()
otp = pd.read_csv('data/facilities/OTP_Geocoded.csv'); otp = otp[otp.ADMH_2019].copy(); otp['X'], otp['Y'] = tr.transform(otp.Longitude.values, otp.Latitude.values)
cenx = co.merge(cen[['GEOID', 'X', 'Y']], on='GEOID', suffixes=('', '_c'))
wcol = {'Enforcement (arrests)': 'ARR_ALL', 'Health (ER visits)': 'ER_N', 'Health (SUD treatment)': 'SUD_N'}
fig, axs = plt.subplots(1, 3, figsize=(16.5, 8.0)); plt.subplots_adjust(wspace=0.03)
PAN = [('Enforcement (arrests)', '(a) Enforcement lens: drug arrests', '#1F4E9C'), ('Health (ER visits)', '(b) Health lens: overdose ER visits', '#1B7837'),
       ('Health (SUD treatment)', '(c) Health-service lens: SUD treatment', '#7B3294')]
for ax, (lens, ttl, colr) in zip(axs, PAN):
    r = R[R.Lens == lens].iloc[0]; sel = [s.strip() for s in r['Selected counties'].split(';')]
    si = [co.index[co.NAME == s][0] for s in sel]
    pos = [co.index.get_loc(i) for i in si]
    covered = (M[:, pos] <= 45).any(axis=1)
    w = co[wcol[lens]].fillna(0).values; pct = 100 * w[covered].sum() / w.sum()
    print(lens, sel, round(pct, 2), 'xlsx', round(r['Coverage (%)'], 2), covered.sum(), r['Counties covered'])
    assert abs(pct - r['Coverage (%)']) < 0.01
    base(ax)
    light = {'#1F4E9C': '#C6D4EA', '#1B7837': '#CBE6CF', '#7B3294': '#E1D1EA'}[colr]
    co[~covered].plot(ax=ax, color='white', zorder=4); co[covered].plot(ax=ax, color=light, zorder=4)
    co.loc[si].plot(ax=ax, color=colr, zorder=4.5)
    outline(ax, lw=0.3, col='#9A9A9A'); (interstates(ax) if roads is not None else None)
    div.boundary.plot(ax=ax, color='#303030', linewidth=1.3, linestyle=(0, (5, 2)), zorder=7.5)
    for d_ in div.itertuples():
        p_ = d_.geometry.representative_point()
        ax.text(p_.x, p_.y, d_.DIV, fontsize=11, fontweight='bold', color='#303030', ha='center', va='center', zorder=9, alpha=0.75,
                path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])
    c7 = cenx.set_index('NAME').loc[sel]
    ax.scatter(c7.X, c7.Y, marker='*', s=150, c='#E69800', edgecolor='black', linewidths=0.6, zorder=11)
    ax.scatter(otp.X, otp.Y, marker='^', s=26, c='#B2182B', edgecolor='white', linewidths=0.5, zorder=10)
    for s in sel:
        rr = co[co.NAME == s].iloc[0]; ax.annotate(s, (c7.loc[s, 'X'], c7.loc[s, 'Y']), xytext=(0, -9), textcoords='offset points', ha='center', va='top',
                                                   fontsize=7, fontweight='bold', zorder=12, path_effects=HALO)
    legend(ax, f'p = 7, 45-minute standard\nCoverage: {pct:.1f}% of demand', [
        patch(colr, 'Selected county'), Line2D([], [], ls='none', marker='*', markersize=11, markerfacecolor='#E69800', markeredgecolor='black', label='Population center (site)'),
        patch(light, f'Covered within 45 min (n = {covered.sum()})'), patch('white', 'Not covered'),
        Line2D([], [], color='#303030', lw=1.3, ls=(0, (5, 2)), label='ADETF division (A–G)'),
        Line2D([], [], ls='none', marker='^', markersize=6, markerfacecolor='#B2182B', markeredgecolor='white', label='Opioid treatment program (21; ADMH 2019)')], fs=6.8)
    panel_title(ax, ttl); scale_north(ax)
save(fig, 'State_MCLP_p7_T45.png')
# reference map: OTPs geocoded + ADETF divisions
fig, ax = plt.subplots(figsize=(6.6, 8.6)); base(ax)
DC = dict(zip('ABCDEFG', ['#FBB4AE', '#B3CDE3', '#CCEBC5', '#DECBE4', '#FED9A6', '#FFFFCC', '#E5D8BD']))
for d_, c_ in DC.items(): co[co.DIV == d_].plot(ax=ax, color=c_, zorder=4)
outline(ax, lw=0.3, col='#9A9A9A'); div.boundary.plot(ax=ax, color='#303030', linewidth=1.2, zorder=7.5); (interstates(ax) if roads is not None else None)
for d_ in div.itertuples():
    p_ = d_.geometry.representative_point(); ax.text(p_.x, p_.y + (-45000 if d_.DIV == 'F' else 15000), d_.DIV, fontsize=13, fontweight='bold', color='#303030', ha='center', zorder=9, path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])
ax.scatter(otp.X, otp.Y, marker='^', s=46, c='#B2182B', edgecolor='white', linewidths=0.6, zorder=10)
OF = {'Bessemer': (-5, -3, 'right', 'top'), 'Birmingham': (6, 2, 'left', 'bottom'), 'Huntsville': (6, 0, 'left', 'center'), 'Mobile': (6, 0, 'left', 'center'), 'Grand Bay': (-6, 0, 'right', 'center'), 'Alabaster': (6, -2, 'left', 'top'), 'Oxford': (6, 0, 'left', 'center'), 'Gadsden': (6, 0, 'left', 'center')}
for c_, gq in otp.groupby('City'):
    k = len(gq); x, y = gq.X.mean(), gq.Y.mean(); dx, dy, ha, va = OF.get(c_, (6, 0, 'left', 'center'))
    ax.annotate(c_ + (f' ({k})' if k > 1 else ''), (x, y), xytext=(dx, dy), textcoords='offset points', ha=ha, va=va, fontsize=7, zorder=12, path_effects=HALO)
legend(ax, 'Reference networks', [Line2D([], [], ls='none', marker='^', markersize=7, markerfacecolor='#B2182B', markeredgecolor='white', label='Opioid treatment program\n(21 in 15 counties; ADMH 2019)')]
       + [patch(DC[d_], f'ADETF division {d_} (n = {(co.DIV == d_).sum()})') for d_ in 'ABCDEFG'], fs=7)
scale_north(ax); save(fig, 'State_Reference_OTP_ADETF.png')
