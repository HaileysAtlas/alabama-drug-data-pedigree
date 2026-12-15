# Figure 7: own-lens vs cross-lens coverage of arrests and ED visits by number of sites, 30/45/60 minutes (count demand, suppressed = 0).
import pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
plt.rcParams.update({'font.family': ['EB Garamond', 'DejaVu Serif']})
C = pd.read_excel('results/State_Lens_Allocation_Results.xlsx', 'Cross_Lens')
C = C[(C['Demand form'] == 'count') & (C.Suppressed == 'zero')]
EN, ER = 'Enforcement (arrests)', 'Health (ER visits)'; BL, OR = '#1F4E79', '#C77700'
P = sorted(C.p.unique())
fig, axs = plt.subplots(1, 3, figsize=(16, 6.6), sharey=True); plt.subplots_adjust(wspace=0.06, bottom=0.28)
for ax, T, lab in zip(axs, (30, 45, 60), 'abc'):
    d = C[C['T (min)'] == T]
    g = lambda o, e: d[(d['Optimized for'] == o) & (d['Evaluated on'] == e)].sort_values('p')['Coverage (%)'].values
    ax.plot(P, g(EN, EN), '-o', color=BL, lw=2.2, ms=5); ax.plot(P, g(ER, EN), '--', color=BL, lw=1.6)
    ax.plot(P, g(ER, ER), '-o', color=OR, lw=2.2, ms=5); ax.plot(P, g(EN, ER), '--', color=OR, lw=1.6)
    ax.set_xticks(P); ax.set_ylim(0, 100); ax.grid(color='#E6E6E6', lw=0.8); ax.set_axisbelow(True)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    ax.set_xlabel('Number of sites (p)', fontsize=13); ax.tick_params(labelsize=11)
    ax.set_title(f'({lab}) {T}-minute standard', loc='left', fontsize=14)
axs[0].set_ylabel('Demand covered (%)', fontsize=13)
H = [Line2D([], [], color=BL, lw=2.2, marker='o', label='Arrests covered, enforcement-optimal sites'), Line2D([], [], color=OR, lw=2.2, marker='o', label='ED visits covered, ED-optimal sites'),
     Line2D([], [], color=BL, lw=1.6, ls='--', label='Arrests covered, ED-optimal sites'), Line2D([], [], color=OR, lw=1.6, ls='--', label='ED visits covered, enforcement-optimal sites')]
fig.legend(handles=H, loc='lower center', ncol=2, frameon=False, fontsize=12, bbox_to_anchor=(0.5, 0.03))
fig.savefig('figures/Fig_State_Lens_Coverage.png', dpi=250, bbox_inches='tight'); plt.close(fig)
