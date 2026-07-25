import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.path import Path
import matplotlib.patches as mpatches

plt.rcParams.update({'font.family': 'DejaVu Sans'})

# ============================================================
# FIGURE B1: SYSTEM ARCHITECTURE
# ============================================================
fig, ax = plt.subplots(figsize=(9.5, 7.5))
ax.set_xlim(0, 10); ax.set_ylim(0, 13)
ax.axis('off')

def box(x, y, w, h, text, fc='#F3F5F2', ec='#171F26', fontsize=9.5, fontweight='normal', textcolor='#171F26'):
    rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08,rounding_size=0.12",
                           linewidth=1.3, edgecolor=ec, facecolor=fc)
    ax.add_patch(rect)
    ax.text(x + w/2, y + h/2, text, ha='center', va='center', fontsize=fontsize,
            fontweight=fontweight, color=textcolor, wrap=True)

def arrow(x1, y1, x2, y2, color='#55626C'):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='-|>', color=color, lw=1.4, shrinkA=2, shrinkB=2))

# Layer 1: Data sources
box(0.4, 11.6, 9.2, 0.9, 'Synthea Synthetic Patient Dataset  \u2014  patients, conditions, careplans, medications, procedures, encounters (CSV)',
    fc='#EDEFEA', fontsize=9.5, fontweight='bold')

arrow(5, 11.6, 5, 10.9)

# Layer 2: Preprocessing
box(0.4, 9.9, 4.4, 1.0, 'Patient Profile Builder\n(demographics + 201-condition vector,\nMin-Max normalised)', fc='#DCEAE7', ec='#2E655F')
box(5.2, 9.9, 4.4, 1.0, 'Intervention Catalog Builder\n(418 items: careplans + medications\n+ procedures, reason-code mapped)', fc='#F3E1DA', ec='#A85238')

arrow(2.6, 9.9, 2.6, 9.2)
arrow(7.4, 9.9, 7.4, 9.2)
arrow(2.6, 9.2, 7.4, 9.2, color='none')

# Layer 3: Train/test split
box(0.4, 8.3, 9.2, 0.8, '80/20 Leave-Out Split per Patient  \u2192  Binary Patient\u2013Item Interaction Matrix (113 \u00d7 418)',
    fc='#EDEFEA', fontsize=9.5)

arrow(5, 8.3, 5, 7.6)

# Layer 4: Three engines
box(0.3, 6.5, 2.9, 1.0, 'Content-Based\nFiltering\n(cosine similarity,\ncondition profile)', fc='#F3E1DA', ec='#A85238')
box(3.55, 6.5, 2.9, 1.0, 'Collaborative\nFiltering\n(15-NN patient\nsimilarity)', fc='#DCEAE7', ec='#2E655F')
box(6.8, 6.5, 2.9, 1.0, 'Hybrid Model\n(\u03B1 = 0.3, tuned via\n5-fold CV)', fc='#F1E6C9', ec='#B5872C')

arrow(1.75, 6.5, 5, 5.9)
arrow(5, 6.5, 5, 5.9)
arrow(8.25, 6.5, 5, 5.9)

# Layer 5: Evaluation
box(2.5, 5.0, 5, 0.9, 'Evaluation Module\nPrecision@K, Recall@K, NDCG@K, Hit Ratio@K  (K = 5, 10, 20)', fc='#EDEFEA', fontsize=9)

arrow(5, 5.0, 5, 4.3)

# Layer 6: Engage prototype
box(0.4, 3.1, 9.2, 1.0, 'Engage Prototype  \u2014  Role Gate (Care Team / Patient) \u2014 offline single-file HTML application',
    fc='#171F26', textcolor='#EDEFEA', fontsize=9.5, fontweight='bold', ec='#171F26')

arrow(2.8, 3.1, 2.8, 2.4)
arrow(7.2, 3.1, 7.2, 2.4)

box(0.4, 1.3, 4.4, 1.0, 'Care Team Console\nRoster \u2022 Recommended Care \u2022 Compare\nEngines \u2022 System Insights \u2022 Enroll Patient', fc='#F3F5F2', fontsize=8.5)
box(5.2, 1.3, 4.4, 1.0, 'Patient App\nSign-in / Self-Enroll \u2022 Recommended\nfor You \u2022 Progress \u2022 Mark Done/Skip', fc='#F3F5F2', fontsize=8.5)

arrow(2.6, 1.3, 2.6, 0.6)
arrow(7.4, 1.3, 7.4, 0.6)
box(0.4, 0.0, 9.2, 0.55, 'Browser localStorage  (new patients \u2022 engagement actions) \u2014 no server, no external network required',
    fc='#FBE2DE', ec='#7A211C', fontsize=8.5, fontweight='bold', textcolor='#7A211C')

ax.set_title('Figure B1: System Architecture', fontsize=13, fontweight='bold', family='serif', pad=14)
fig.tight_layout()
fig.savefig('supp_shots/B1_system_architecture.png', dpi=160)
plt.close(fig)
print('Saved B1_system_architecture.png')

# ============================================================
# FIGURE B2: DSR PROJECT LIFECYCLE
# ============================================================
fig, ax = plt.subplots(figsize=(11, 3.6))
ax.set_xlim(0, 11); ax.set_ylim(0, 3)
ax.axis('off')

phases = [
    ('1. Problem\nIdentification', 'Generic patient\ncommunication;\nlow engagement'),
    ('2. Objectives\nDefinition', 'Four research\nobjectives derived\nfrom literature gaps'),
    ('3. Design', 'Patient profile,\nintervention catalog,\nmodel & prototype design'),
    ('4. Development', 'Data pipeline,\nCBF/CF/Hybrid models,\nEngage prototype built'),
    ('5. Demonstration', 'Prototype run across\n113 patients, both\nCare Team & Patient roles'),
    ('6. Evaluation', 'Precision/Recall/NDCG/\nHit Ratio; automated\nfunctional testing'),
    ('7. Communication', 'Thesis chapters,\nsupporting document,\nsource artifacts'),
]
n = len(phases)
w = 1.35
gap = (11 - n*w) / (n+1)
x = gap
colors = ['#EDEFEA','#DCEAE7','#F3E1DA','#F1E6C9','#DCEAE7','#F3E1DA','#F1E6C9']
for i, (title, desc) in enumerate(phases):
    rect = FancyBboxPatch((x, 0.9), w, 1.7, boxstyle="round,pad=0.06,rounding_size=0.1",
                           linewidth=1.2, edgecolor='#171F26', facecolor=colors[i])
    ax.add_patch(rect)
    ax.text(x + w/2, 2.25, title, ha='center', va='center', fontsize=8.7, fontweight='bold')
    ax.text(x + w/2, 1.45, desc, ha='center', va='center', fontsize=7.3)
    if i < n-1:
        ax.annotate('', xy=(x+w+gap-0.05, 1.75), xytext=(x+w+0.05, 1.75),
                    arrowprops=dict(arrowstyle='-|>', color='#55626C', lw=1.3))
    x += w + gap

ax.set_title('Figure B2: Project Lifecycle (Design Science Research Phases)', fontsize=12.5, fontweight='bold', family='serif', pad=10)
fig.tight_layout()
fig.savefig('supp_shots/B2_project_lifecycle.png', dpi=160)
plt.close(fig)
print('Saved B2_project_lifecycle.png')
