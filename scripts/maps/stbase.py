# Alabama county maps in the National map style (light canvas, pale states, boxed legend, scale bar, north arrow; EPSG:5070).
import re, numpy as np, pandas as pd, geopandas as gpd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle, FancyArrow, Patch
from matplotlib.lines import Line2D
from shapely.geometry import box
plt.rcParams.update({'font.family': ['EB Garamond', 'DejaVu Serif'], 'hatch.linewidth': 0.5})
SP = 'scripts/maps/'
U = ''
WATER, OTHER, STATE, ORANGE = '#D4E6F2', '#EAEFF3', '#A9AFB3', '#E69800'
MI = 1609.344; HALO = [pe.withStroke(linewidth=2.0, foreground='white')]
co = gpd.read_file('scripts/maps/geo/counties.json'); co = co[co.STATE == '01'].copy()
co['GEOID'] = co.STATE + co.COUNTY; co = co.to_crs(5070)
J = pd.read_csv('results/Alabama_County_Join_2019.csv', dtype={'GEOID': str})
co = co.merge(J, on='GEOID', how='left'); assert co.COUNTY_y.notna().all() and len(co) == 67
co['NAME'] = co.COUNTY_y
st = gpd.read_file('data/raw/naturalearth/ne_50m_admin_1_states_provinces.geojson'); st = st[st.adm0_a3 == 'USA'].to_crs(5070)
al = None
x0, y0, x1, y1 = co.total_bounds; pad = 30000
EXT = (x0 - pad - 15000, x1 + pad + 150000, y0 - pad - 75000, y1 + pad)
try:
    roads = gpd.read_file('data/raw/tl_2023_us_primaryroads.shp', bbox=(-89.5, 29.8, -84.3, 35.4)).to_crs(5070)
    roads = roads[roads.FULLNAME.fillna('').str.match(r'^I-\s*\d')]
except Exception:
    roads = None
cen = pd.read_csv('data/al_cenpop2020.csv')
from pyproj import Transformer
tr = Transformer.from_crs(4326, 5070, always_xy=True)
cen['X'], cen['Y'] = tr.transform(cen.LONGITUDE.values, cen.LATITUDE.values)
cen['GEOID'] = cen.GEOID.astype(str).str.zfill(5)
al = co[['geometry']].dissolve()
lp = co.geometry.representative_point(); co['LX'], co['LY'] = lp.x, lp.y

def base(ax, ext=EXT, roads_on=True):
    ax.set_facecolor(WATER)
    st.plot(ax=ax, color=OTHER, edgecolor=STATE, linewidth=0.6, zorder=1)
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_aspect('equal')
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_edgecolor('#7F7F7F'); s.set_linewidth(0.8)
    for n, xy in (('GEORGIA', (-84.55, 32.3)), ('TENNESSEE', (-86.7, 35.25)), ('FLORIDA', (-86.0, 30.62))):
        x, y = tr.transform(*xy); ax.text(x, y, n, fontsize=7, color='#8A9096', ha='center', va='center', zorder=2, style='italic', clip_on=True)
    # Mississippi: only a thin strip is visible, so the label runs vertically inside it
    _, y = tr.transform(-88.6, 32.45); ax.text(ext[0] + 0.022 * (ext[1] - ext[0]), y, 'MISSISSIPPI', fontsize=7, color='#8A9096', ha='center', va='center', rotation=90, zorder=2, style='italic', clip_on=True)
    x, y = tr.transform(-86.9, 29.85); ax.text(x, y, 'Gulf of Mexico', fontsize=7, color='#4F7A99', ha='center', style='italic', zorder=2, clip_on=True)
def outline(ax, lw=0.35, col='#6E6E6E'):
    co.boundary.plot(ax=ax, color=col, linewidth=lw, zorder=6)
    al.boundary.plot(ax=ax, color='#404040', linewidth=0.9, zorder=7)
def interstates(ax):
    roads.plot(ax=ax, color='#8C8C8C', linewidth=0.7, zorder=5, alpha=0.8)
def names(ax, which=None, fs=5.6, bold=()):
    for r in co.itertuples():
        if which is not None and r.NAME not in which: continue
        ax.text(r.LX, r.LY, r.NAME, fontsize=fs, ha='center', va='center', zorder=12, path_effects=HALO,
                fontweight='bold' if r.NAME in bold else 'normal')
def legend(ax, title, entries, loc='lower right', fs=7.5, ncol=1, anchor=None):
    lg = ax.legend(handles=entries, title=title, loc=loc, bbox_to_anchor=anchor, frameon=True, fancybox=False, edgecolor='#404040', framealpha=1,
                   fontsize=fs, title_fontsize=fs + 0.5, borderpad=0.7, labelspacing=0.5, handlelength=2.0, handleheight=1.2, handletextpad=0.7,
                   alignment='left', ncol=ncol)
    lg.get_frame().set_linewidth(0.8); lg.set_zorder(20); return lg
def scale_north(ax, ext=EXT, frac=(0.05, 0.035)):
    W, H = ext[1] - ext[0], ext[3] - ext[2]; sx, sy = ext[0] + frac[0] * W, ext[2] + frac[1] * H; tot = 50 * MI
    ax.add_patch(Rectangle((sx - 0.03 * W, sy - 0.02 * H), tot + 0.27 * W, 0.075 * H, fc='white', ec='#404040', lw=0.8, zorder=19))
    for u, v, f in [(0, 12.5, 'black'), (12.5, 25, 'white'), (25, 50, 'black')]:
        ax.add_patch(Rectangle((sx + u * MI, sy), (v - u) * MI, 0.008 * H, fc=f, ec='black', lw=0.6, zorder=20))
    for v in (0, 25, 50): ax.text(sx + v * MI, sy + 0.02 * H, f'{v}', ha='center', fontsize=7, zorder=20)
    ax.text(sx + tot + 0.03 * W, sy + 0.004 * H, 'Miles', ha='left', va='center', fontsize=7, zorder=20)
    nx_ = sx + tot + 0.185 * W
    ax.add_patch(FancyArrow(nx_, sy - 0.01 * H, 0, 0.03 * H, width=0.006 * W, head_width=0.03 * W, head_length=0.012 * H, fc='black', ec='black', zorder=20))
    ax.text(nx_, sy + 0.028 * H, 'N', ha='center', va='bottom', fontsize=7.5, zorder=20)
def panel_title(ax, t):
    ax.set_title(t, fontsize=10, loc='left', pad=4)
def patch(fc, label, hatch=None, ec='#6E6E6E'):
    return Patch(facecolor=fc, edgecolor=ec, hatch=hatch, linewidth=0.5, label=label)
def save(fig, fn):
    for a in fig.axes: a.set_xlabel(''); a.set_ylabel('')
    fig.savefig('figures/' + fn, dpi=300, bbox_inches='tight', pad_inches=0.05); plt.close(fig)
