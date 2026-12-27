# Figure: SUD treatment relative to modeled overdose mortality, by drive time to the nearest OTP county (Paper 3 Figure 10;
# dissertation Figure 38). Run from the repository root after scripts/Service_Access_Underestimation.py.
exec(open('scripts/maps/stbase.py').read())
import matplotlib.colors as mcolors
plt.rcParams.update({'font.family': ['EB Garamond', 'DejaVu Serif'], 'font.size': 8, 'axes.spines.top': False, 'axes.spines.right': False})
D = pd.read_csv('results/Service_Access_Underestimation.csv'); D['GEOID'] = D.GEOID.astype(str).str.zfill(5)
g = co.merge(D[['GEOID', 'TREATED_PCT_OF_EXPECTED', 'FLAG_UNDERESTIMATED', 'HAS_OTP']], on='GEOID', how='left')
otp = pd.read_csv('data/facilities/OTP_Geocoded.csv'); otp = otp[otp.ADMH_2019]
otp['X'], otp['Y'] = tr.transform(otp.Longitude.values, otp.Latitude.values)
fig = plt.figure(figsize=(7.2, 4.8))
axa = fig.add_axes([0.10, 0.30, 0.38, 0.62]); axb = fig.add_axes([0.53, 0.02, 0.46, 0.92])
F = D.FLAG_UNDERESTIMATED
axa.axhline(100, color='#8C8C8C', lw=0.7, ls=(0, (3, 2)), zorder=1)
axa.scatter(D.MIN_TO_OTP[~F & ~D.HAS_OTP], D.TREATED_PCT_OF_EXPECTED[~F & ~D.HAS_OTP], s=16, c='#BDBDBD', edgecolor='#636363', lw=0.4, zorder=2, label='Other county')
axa.scatter(D.MIN_TO_OTP[D.HAS_OTP & ~F], D.TREATED_PCT_OF_EXPECTED[D.HAS_OTP & ~F], s=22, marker='^', c='#2166AC', edgecolor='white', lw=0.4, zorder=3, label='County with an OTP (ADMH 2019)')
axa.scatter(D.MIN_TO_OTP[F], D.TREATED_PCT_OF_EXPECTED[F], s=30, marker='D', c='#B2182B', edgecolor='white', lw=0.4, zorder=4, label='Flagged: top third of modeled mortality,\nbottom third of treatment relative to it')
for lo, hi in [(-1, 30), (30, 60), (60, 200)]:
    m = (D.MIN_TO_OTP > lo) & (D.MIN_TO_OTP <= hi); ym = D.TREATED_PCT_OF_EXPECTED[m].median()
    axa.plot([D.MIN_TO_OTP[m].min(), D.MIN_TO_OTP[m].max()], [ym, ym], color='#252525', lw=1.6, zorder=5, solid_capstyle='butt', label='Median, 0–30, 30–60, >60 min' if lo == -1 else None)
for c_, (dx, dy) in {'Escambia': (8, -10), 'Conecuh': (5, -5), 'Baldwin': (-5, -4), 'St. Clair': (5, 2), 'Walker': (5, -2)}.items():
    r = D[D.COUNTY == c_].iloc[0]
    axa.annotate(c_, (r.MIN_TO_OTP, r.TREATED_PCT_OF_EXPECTED), xytext=(dx, dy), textcoords='offset points', fontsize=7, ha='left' if dx >= 0 else 'right', va='center')
axa.set_xlabel('Drive time to nearest county with an OTP (min)'); axa.set_ylabel('SUD treatment, % of expected\nfrom modeled overdose mortality')
axa.set_yscale('log'); axa.set_yticks([25, 50, 100, 200, 400]); axa.set_yticklabels(['25', '50', '100', '200', '400']); axa.minorticks_off(); axa.margins(0.04)
axa.legend(loc='upper left', bbox_to_anchor=(-0.02, -0.17), fontsize=7, frameon=False)
axa.set_title('Treatment falls short far from programs', loc='left', fontsize=9)
axa.text(-0.24, 1.02, 'a', transform=axa.transAxes, fontweight='bold', fontsize=10)
base(axb)
norm_ = mcolors.TwoSlopeNorm(vmin=25, vcenter=100, vmax=400); cmap = plt.get_cmap('RdBu')
g['col'] = [mcolors.to_hex(cmap(norm_(min(max(v, 25), 400)))) for v in g.TREATED_PCT_OF_EXPECTED]
g.plot(ax=axb, color=g.col, edgecolor='#6E6E6E', linewidth=0.3, zorder=4)
g[g.FLAG_UNDERESTIMATED].boundary.plot(ax=axb, color='#111111', linewidth=1.3, zorder=8)
al.boundary.plot(ax=axb, color='#404040', linewidth=0.9, zorder=7)
axb.scatter(otp.X, otp.Y, marker='^', s=22, c='#FFD92F', edgecolor='#252525', linewidths=0.5, zorder=10)
shift = {'Russell': (-26000, 0), 'Mobile': (-22000, 18000), 'Baldwin': (14000, -8000), 'Conecuh': (0, 6000), 'Shelby': (16000, -9000)}
for r in g[g.FLAG_UNDERESTIMATED].itertuples():
    dx, dy = shift.get(r.NAME, (0, 0)); axb.text(r.LX + dx, r.LY + dy, r.NAME, fontsize=7, ha='center', va='center', zorder=12, path_effects=HALO)
cax = fig.add_axes([0.905, 0.42, 0.014, 0.38]); cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm_, cmap=cmap), cax=cax, ticks=[25, 50, 100, 200, 400])
cb.ax.set_yticklabels(['≤25', '50', '100', '200', '≥400'], fontsize=7); cb.set_label('Treated, % of expected', fontsize=7.5)
legend(axb, None, [Line2D([], [], marker='^', ls='', mfc='#FFD92F', mec='#252525', ms=6, label='OTP (ADMH 2019)'),
                   Patch(facecolor='none', edgecolor='#111111', linewidth=1.3, label='Flagged county')], loc='lower right', fs=7)
axb.set_xlabel(''); axb.set_ylabel(''); axb.set_title('Where treatment records understate need', loc='left', fontsize=9)
axb.text(-0.06, 1.02, 'b', transform=axb.transAxes, fontweight='bold', fontsize=10)
fig.savefig('figures/Fig_Service_Access_Underestimation.png', dpi=400, bbox_inches='tight'); plt.close(fig)
