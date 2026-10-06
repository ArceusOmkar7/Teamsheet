"""
generate_slide_diagrams.py
==========================
Generates 7 compact, slide-ready SVG diagrams (one per PPT slide).
Each is 800 × 450 px (16:9), self-contained, uses a unified design token system,
and contains exactly one visual concept with no text walls.

Design language (impeccable + research paper):
- Background: #FAFAF8 (warm white, not pure white, not cream)
- Accent 1:   #2D4E8A  (deep navy — authority, structure)
- Accent 2:   #E05C2D  (warm terracotta — contrast, highlight)
- Accent 3:   #3A9E6E  (forest green — secondary success)
- Neutral:    #6B7280  (cool grey for sub-labels)
- Type:       Inter for labels, JetBrains Mono for code/values
- Math:       Encoded as clean Unicode, no raw LaTeX
- Borders:    #D4D8E0 at 1px
- Shadow:     none (flat academic style)
"""

from pathlib import Path

OUT = Path("docs/diagrams")
OUT.mkdir(parents=True, exist_ok=True)

FONT_IMPORT = """@import url('https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,400;0,500;0,600;0,700;1,400&family=JetBrains+Mono:wght@400;500;600&display=swap');"""

STYLE = """
  text { font-family: 'Inter', system-ui, sans-serif; }
  .mono { font-family: 'JetBrains Mono', monospace; }
  .title { font-size: 15px; font-weight: 700; fill: #1A2035; }
  .subtitle { font-size: 11px; font-weight: 400; fill: #6B7280; font-style: italic; }
  .label { font-size: 11.5px; font-weight: 600; fill: #1A2035; }
  .sublabel { font-size: 9.5px; font-weight: 400; fill: #6B7280; }
  .mono-val { font-family: 'JetBrains Mono', monospace; font-size: 10px; font-weight: 600; fill: #2D4E8A; }
  .navy { fill: #2D4E8A; }
  .terr { fill: #E05C2D; }
  .green { fill: #3A9E6E; }
  .grey { fill: #6B7280; }
"""

def wrap(content: str, title: str, subtitle: str) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450" width="800" height="450">
  <defs>
    <style>
      {FONT_IMPORT}
      {STYLE}
    </style>
    <marker id="arr" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M 0 1 L 7 4 L 0 7 z" fill="#2D4E8A"/>
    </marker>
    <marker id="arr-g" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M 0 1 L 7 4 L 0 7 z" fill="#3A9E6E"/>
    </marker>
    <marker id="arr-n" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M 0 1 L 7 4 L 0 7 z" fill="#6B7280"/>
    </marker>
    <marker id="arr-r" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="5" markerHeight="5" orient="auto">
      <path d="M 0 1 L 7 4 L 0 7 z" fill="#E05C2D"/>
    </marker>
  </defs>
  <!-- Background -->
  <rect width="800" height="450" fill="#FAFAF8"/>
  <!-- Top rule -->
  <rect x="0" y="0" width="800" height="3" fill="#2D4E8A"/>
  <!-- Title block -->
  <text x="24" y="30" class="title">{title}</text>
  <text x="24" y="46" class="subtitle">{subtitle}</text>
  <line x1="24" y1="54" x2="776" y2="54" stroke="#D4D8E0" stroke-width="1"/>
  <!-- Content -->
  {content}
</svg>'''

# ═══════════════════════════════════════════════════════════════════════════════
# DIAGRAM 1: Multi-Modal System Architecture (Slide 1)
# Three input lanes → central feature engine → dual output tracks
# ═══════════════════════════════════════════════════════════════════════════════
def diag1_system_overview() -> str:
    content = '''
  <!-- Three input lanes (left column) -->
  <!-- Lane 1: Match Events -->
  <g transform="translate(24,70)">
    <rect width="155" height="62" rx="4" fill="#EEF2FA" stroke="#2D4E8A" stroke-width="1.2"/>
    <rect width="155" height="4" rx="2" fill="#2D4E8A"/>
    <text x="77" y="20" text-anchor="middle" class="label" font-size="10.5">Match Event Logs</text>
    <text x="77" y="34" text-anchor="middle" class="sublabel">2,320 Fixtures · 6 Seasons</text>
    <text x="77" y="47" text-anchor="middle" class="mono-val">Opta / StatsBomb / Understat</text>
  </g>

  <!-- Lane 2: Player Data -->
  <g transform="translate(24,144)">
    <rect width="155" height="62" rx="4" fill="#EEF2FA" stroke="#2D4E8A" stroke-width="1.2"/>
    <rect width="155" height="4" rx="2" fill="#2D4E8A"/>
    <text x="77" y="20" text-anchor="middle" class="label" font-size="10.5">Player & Squad Data</text>
    <text x="77" y="34" text-anchor="middle" class="sublabel">55,174 player-match logs</text>
    <text x="77" y="47" text-anchor="middle" class="mono-val">FPL · injury flags · lineups</text>
  </g>

  <!-- Lane 3: Broadcast Video -->
  <g transform="translate(24,218)">
    <rect width="155" height="62" rx="4" fill="#FEF4EE" stroke="#E05C2D" stroke-width="1.2"/>
    <rect width="155" height="4" rx="2" fill="#E05C2D"/>
    <text x="77" y="20" text-anchor="middle" class="label" font-size="10.5">Broadcast Video</text>
    <text x="77" y="34" text-anchor="middle" class="sublabel">YOLOv8 · ByteTrack · Homography</text>
    <text x="77" y="47" text-anchor="middle" class="mono-val">Spatial Tracking Metrics</text>
  </g>

  <!-- Arrows from inputs to feature engine -->
  <line x1="180" y1="101" x2="260" y2="175" stroke="#2D4E8A" stroke-width="1.3" marker-end="url(#arr)"/>
  <line x1="180" y1="175" x2="260" y2="190" stroke="#2D4E8A" stroke-width="1.3" marker-end="url(#arr)"/>
  <line x1="180" y1="249" x2="260" y2="210" stroke="#E05C2D" stroke-width="1.3" marker-end="url(#arr-r)"/>

  <!-- Central Feature Engine -->
  <g transform="translate(265,120)">
    <rect width="175" height="140" rx="6" fill="#1A2035" stroke="#2D4E8A" stroke-width="1.5"/>
    <text x="87" y="24" text-anchor="middle" font-size="11.5" font-weight="700" fill="#FFFFFF">Feature Engine</text>
    <line x1="16" y1="32" x2="159" y2="32" stroke="#2D4E8A" stroke-width="0.8"/>
    <text x="87" y="50" text-anchor="middle" class="sublabel" fill="#94A3B8">Elo · Form Decay · Rest</text>
    <text x="87" y="64" text-anchor="middle" class="sublabel" fill="#94A3B8">xG Differentials · Z-Scores</text>
    <text x="87" y="78" text-anchor="middle" class="sublabel" fill="#94A3B8">Congestion · Spatial Metrics</text>
    <line x1="16" y1="90" x2="159" y2="90" stroke="#2D4E8A" stroke-width="0.8"/>
    <text x="87" y="108" text-anchor="middle" font-size="10" font-weight="600" fill="#60A5FA">61 Canonical Features</text>
    <text x="87" y="124" text-anchor="middle" class="mono" font-size="9" fill="#60A5FA">ℝ⁶¹ + ℝ⁶ → ℝ⁶⁷ fused</text>
  </g>

  <!-- Arrows from Feature Engine to Models -->
  <line x1="441" y1="175" x2="505" y2="148" stroke="#6B7280" stroke-width="1.3" marker-end="url(#arr-n)"/>
  <line x1="441" y1="190" x2="505" y2="220" stroke="#6B7280" stroke-width="1.3" marker-end="url(#arr-n)"/>

  <!-- Model Box 1: GBDTs -->
  <g transform="translate(510,100)">
    <rect width="140" height="72" rx="4" fill="#F0FDF4" stroke="#3A9E6E" stroke-width="1.2"/>
    <rect width="140" height="4" rx="2" fill="#3A9E6E"/>
    <text x="70" y="20" text-anchor="middle" class="label" font-size="10.5">Tree Ensembles</text>
    <text x="70" y="34" text-anchor="middle" class="sublabel">CatBoost · XGBoost · LightGBM</text>
    <text x="70" y="50" text-anchor="middle" class="mono-val" fill="#3A9E6E">depth ≤ 2 · L₂ regularized</text>
  </g>

  <!-- Model Box 2: MatchOrdinalNet -->
  <g transform="translate(510,192)">
    <rect width="140" height="72" rx="4" fill="#FEF4EE" stroke="#E05C2D" stroke-width="1.2"/>
    <rect width="140" height="4" rx="2" fill="#E05C2D"/>
    <text x="70" y="20" text-anchor="middle" class="label" font-size="10.5">MatchOrdinalNet</text>
    <text x="70" y="34" text-anchor="middle" class="sublabel">Dual-Head · 1X2 + Margin</text>
    <text x="70" y="50" text-anchor="middle" class="mono-val" fill="#E05C2D">ℒ = ℒ₁ₓ₂ + 0.35·ℒ_margin</text>
  </g>

  <!-- Arrows to Output -->
  <line x1="651" y1="136" x2="700" y2="155" stroke="#3A9E6E" stroke-width="1.3" marker-end="url(#arr-g)"/>
  <line x1="651" y1="228" x2="700" y2="210" stroke="#E05C2D" stroke-width="1.3" marker-end="url(#arr-r)"/>

  <!-- Output block -->
  <g transform="translate(705,128)">
    <rect width="72" height="125" rx="4" fill="#1A2035" stroke="#2D4E8A" stroke-width="1.2"/>
    <text x="36" y="22" text-anchor="middle" font-size="9" font-weight="700" fill="#FFFFFF">Outputs</text>
    <line x1="8" y1="28" x2="64" y2="28" stroke="#2D4E8A" stroke-width="0.7"/>
    <text x="36" y="46" text-anchor="middle" font-size="8.5" fill="#60A5FA">P(H)</text>
    <text x="36" y="62" text-anchor="middle" font-size="8.5" fill="#60A5FA">P(D)</text>
    <text x="36" y="78" text-anchor="middle" font-size="8.5" fill="#60A5FA">P(A)</text>
    <line x1="8" y1="86" x2="64" y2="86" stroke="#2D4E8A" stroke-width="0.7"/>
    <text x="36" y="104" text-anchor="middle" font-size="8.5" fill="#FCA5A5">Margin</text>
    <text x="36" y="120" text-anchor="middle" font-size="8.5" fill="#FCA5A5">[-3..+3]</text>
  </g>

  <!-- Bottom caption bar -->
  <rect x="0" y="420" width="800" height="30" fill="#F0F4FA"/>
  <text x="24" y="438" class="sublabel" font-size="9">Premier League · 2020/21 – 2025/26 · 6 Seasons · 2,320 Fixtures · 55,174 Player Logs</text>
'''
    return wrap(content,
                "Multi-Modal Match Prediction: System Overview",
                "Three data streams fused into a regularized ensemble, producing calibrated 1X2 probabilities and ordinal victory margin forecasts.")

# ═══════════════════════════════════════════════════════════════════════════════
# DIAGRAM 2: Walk-Forward Validation Timeline (Slide 2)
# ═══════════════════════════════════════════════════════════════════════════════
def diag2_walk_forward() -> str:
    seasons = [
        ("20/21", 0),
        ("21/22", 1),
        ("22/23", 2),
        ("23/24", 3),
        ("24/25", 4),
        ("25/26", 5),
    ]
    bar_w = 90
    gap = 16
    start_x = 60
    row_y = 105

    content = '''
  <!-- X-Axis Label -->
  <text x="400" y="95" text-anchor="middle" class="sublabel">→  Chronological Time (Season)</text>
'''

    fold_colors = [
        ("#2D4E8A", "#60A5FA"),   # train=navy, test=light
        ("#2D4E8A", "#60A5FA"),
        ("#2D4E8A", "#60A5FA"),
        ("#2D4E8A", "#60A5FA"),
        ("#2D4E8A", "#60A5FA"),
        ("#E05C2D", "#FCA5A5"),   # final test = terracotta
    ]

    # Build 5 folds: each fold has an expanding train window and a 1-season test
    for fold_i in range(5):
        fy = row_y + fold_i * 48
        # train bars (seasons 0..fold_i)
        for s in range(fold_i + 1):
            bx = start_x + s * (bar_w + gap)
            color = "#2D4E8A" if fold_i < 4 else "#E05C2D"
            content += f'''
  <rect x="{bx}" y="{fy}" width="{bar_w}" height="26" rx="3" fill="{color}" fill-opacity="0.85"/>
  <text x="{bx + bar_w//2}" y="{fy + 16}" text-anchor="middle" font-size="8.5" font-weight="600" fill="#FFFFFF">{seasons[s][0]} TRAIN</text>
'''
        # test bar (season fold_i + 1)
        test_s = fold_i + 1
        bx = start_x + test_s * (bar_w + gap)
        test_color = "#E05C2D" if fold_i == 4 else "#3A9E6E"
        test_label = "TEST*" if fold_i == 4 else "VAL"
        content += f'''
  <rect x="{bx}" y="{fy}" width="{bar_w}" height="26" rx="3" fill="{test_color}" fill-opacity="0.9"/>
  <text x="{bx + bar_w//2}" y="{fy + 16}" text-anchor="middle" font-size="8.5" font-weight="600" fill="#FFFFFF">{seasons[test_s][0]} {test_label}</text>
  <text x="{bx - 6}" y="{fy + 13}" text-anchor="end" font-size="9" fill="#6B7280">Fold {fold_i+1}</text>
'''

    content += f'''
  <!-- Legend -->
  <rect x="24" y="368" width="14" height="10" rx="2" fill="#2D4E8A"/>
  <text x="44" y="378" font-size="9.5" fill="#6B7280">Training window (expanding)</text>
  <rect x="200" y="368" width="14" height="10" rx="2" fill="#3A9E6E"/>
  <text x="220" y="378" font-size="9.5" fill="#6B7280">Validation season</text>
  <rect x="365" y="368" width="14" height="10" rx="2" fill="#E05C2D"/>
  <text x="385" y="378" font-size="9.5" fill="#6B7280">Final untouched test (25/26)</text>

  <!-- Key insight callout -->
  <rect x="590" y="86" width="185" height="265" rx="4" fill="#1A2035"/>
  <text x="682" y="108" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">Temporal Hygiene</text>
  <line x1="610" y1="115" x2="754" y2="115" stroke="#2D4E8A" stroke-width="0.8"/>
  <text x="610" y="134" font-size="8.5" fill="#94A3B8">No data leaks across</text>
  <text x="610" y="150" font-size="8.5" fill="#94A3B8">season boundaries.</text>
  <text x="610" y="174" font-size="8.5" fill="#94A3B8">Models trained strictly</text>
  <text x="610" y="190" font-size="8.5" fill="#94A3B8">on past to forecast</text>
  <text x="610" y="206" font-size="8.5" fill="#94A3B8">future seasons.</text>
  <line x1="610" y1="222" x2="754" y2="222" stroke="#2D4E8A" stroke-width="0.8"/>
  <text x="610" y="244" font-size="8.5" fill="#60A5FA">Draw freq: 23%</text>
  <text x="610" y="260" font-size="8.5" fill="#60A5FA">Home win: 43%</text>
  <text x="610" y="276" font-size="8.5" fill="#60A5FA">Away win: 34%</text>
  <line x1="610" y1="288" x2="754" y2="288" stroke="#2D4E8A" stroke-width="0.8"/>
  <text x="682" y="310" text-anchor="middle" font-size="8.5" font-weight="600" fill="#FCD34D">Draw recall = 0%</text>
  <text x="682" y="328" text-anchor="middle" font-size="8.5" fill="#94A3B8">under naive argmax</text>
  <text x="682" y="344" text-anchor="middle" font-size="8.5" fill="#94A3B8">→ needs α=1.70 boost</text>
'''
    return wrap(content,
                "Domain Challenges: Temporal Drift & Anti-Leakage Validation",
                "Expanding walk-forward cross-validation: models trained only on past seasons, validated on the immediately following season.")

# ═══════════════════════════════════════════════════════════════════════════════
# DIAGRAM 3: Feature Taxonomy — Visual breakdown of 61 features
# ═══════════════════════════════════════════════════════════════════════════════
def diag3_feature_taxonomy() -> str:
    # Horizontal stacked bar showing feature group proportions
    groups = [
        ("Dynamic Elo", 3,  "#2D4E8A", "Elo_H, Elo_A, ΔElo"),
        ("Rolling Form & xG", 20, "#3A9E6E", "Points, Goals, xG (5-match decay)"),
        ("Rest & Congestion", 11, "#7C5CBF", "Rest diff, 7d/14d fixture counts"),
        ("Squad XI & Fitness", 18, "#E05C2D", "Z-scores: att/def, star absence"),
        ("Tactical Ratios", 9,  "#CA8A04", "Press ratio, bench gap, xG_def"),
    ]
    total = sum(g[1] for g in groups)
    bar_total_w = 680
    bar_y = 155
    bar_h = 52
    x = 60
    
    content = ''

    # stacked bar
    for (name, count, color, desc) in groups:
        w = int((count / total) * bar_total_w)
        content += f'''
  <rect x="{x}" y="{bar_y}" width="{w}" height="{bar_h}" fill="{color}"/>
  <line x1="{x}" y1="{bar_y}" x2="{x}" y2="{bar_y + bar_h}" stroke="#FAFAF8" stroke-width="1.5"/>
'''
        x += w

    # close right edge
    content += f'<rect x="{60 + bar_total_w}" y="{bar_y}" width="1" height="{bar_h}" fill="#FAFAF8"/>\n'
    content += f'<rect x="60" y="{bar_y + bar_h}" width="{bar_total_w}" height="1" fill="#D4D8E0"/>\n'

    # labels below bar
    x = 60
    for (name, count, color, desc) in groups:
        w = int((count / total) * bar_total_w)
        cx = x + w // 2
        content += f'''
  <text x="{cx}" y="{bar_y + 26}" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">{count}</text>
  <text x="{cx}" y="{bar_y + 42}" text-anchor="middle" font-size="8" fill="#FFFFFF">feats</text>
'''
        x += w

    # legend cards below
    x = 60
    card_y = 230
    for (name, count, color, desc) in groups:
        w = int((count / total) * bar_total_w)
        content += f'''
  <rect x="{x}" y="{card_y}" width="{w - 4}" height="90" rx="3" fill="#F5F5F3" stroke="{color}" stroke-width="1.5"/>
  <rect x="{x}" y="{card_y}" width="{w - 4}" height="4" rx="1" fill="{color}"/>
  <text x="{x + (w-4)//2}" y="{card_y + 24}" text-anchor="middle" font-size="9.5" font-weight="700" fill="{color}">{name}</text>
  <text x="{x + (w-4)//2}" y="{card_y + 42}" text-anchor="middle" font-size="8" fill="#6B7280">{desc[:30]}</text>
  <text x="{x + (w-4)//2}" y="{card_y + 56}" text-anchor="middle" font-size="8" fill="#6B7280">{desc[30:] if len(desc)>30 else ""}</text>
  <text x="{x + (w-4)//2}" y="{card_y + 76}" text-anchor="middle" font-size="11" font-weight="700" fill="{color}">{count}</text>
'''
        x += w

    # Total callout
    content += '''
  <!-- Total -->
  <rect x="60" y="68" width="680" height="68" rx="4" fill="#1A2035"/>
  <text x="400" y="94" text-anchor="middle" font-size="13" font-weight="700" fill="#FFFFFF">61 Canonical Pre-Match Features</text>
  <text x="400" y="114" text-anchor="middle" font-size="10" fill="#94A3B8">Standardised via expanding-window StandardScaler · Zero future lookahead guaranteed across all 2,320 fixtures</text>
  <text x="400" y="130" text-anchor="middle" font-size="10" fill="#60A5FA">+  6 spatial vision features from pitch homography  →  67-dimensional fused model input</text>
'''
    return wrap(content,
                "Data Ecosystem: 61 Canonical Features across 5 Engineering Pillars",
                "Feature groups shown proportional to count; all standardised with strict temporal separation to prevent data leakage.")

# ═══════════════════════════════════════════════════════════════════════════════
# DIAGRAM 4: Computer Vision Pipeline (Slide 4)
# Compact left-to-right 4-stage schematic
# ═══════════════════════════════════════════════════════════════════════════════
def diag4_cv_pipeline() -> str:
    content = '''
  <!-- STAGE 1: Video Detection -->
  <g transform="translate(24, 68)">
    <!-- Stage label -->
    <text x="88" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#2D4E8A" letter-spacing="0.08em">STAGE 1</text>
    <rect width="176" height="290" rx="4" fill="#EEF2FA" stroke="#2D4E8A" stroke-width="1.3"/>
    <rect width="176" height="4" rx="2" fill="#2D4E8A"/>

    <!-- Mini pitch frame -->
    <g transform="translate(12, 16)">
      <rect width="152" height="86" rx="3" fill="#15803D" stroke="#166534" stroke-width="1"/>
      <!-- pitch lines -->
      <rect x="10" y="8" width="132" height="70" fill="none" stroke="#ffffff" stroke-width="0.8" opacity="0.8"/>
      <line x1="76" y1="8" x2="76" y2="78" stroke="#ffffff" stroke-width="0.8" opacity="0.8"/>
      <circle cx="76" cy="43" r="16" fill="none" stroke="#ffffff" stroke-width="0.8" opacity="0.8"/>
      <!-- bounding boxes -->
      <rect x="32" y="22" width="10" height="18" fill="none" stroke="#EF4444" stroke-width="1.2"/>
      <rect x="50" y="30" width="10" height="18" fill="none" stroke="#EF4444" stroke-width="1.2"/>
      <rect x="100" y="25" width="10" height="18" fill="none" stroke="#3B82F6" stroke-width="1.2"/>
      <rect x="118" y="38" width="10" height="18" fill="none" stroke="#3B82F6" stroke-width="1.2"/>
      <circle cx="76" cy="48" r="3" fill="#FBBF24" stroke="#000" stroke-width="0.5"/>
    </g>

    <text x="88" y="118" text-anchor="middle" class="label" font-size="11">Object Detection</text>
    <text x="88" y="133" text-anchor="middle" class="sublabel">YOLOv8 / YOLOv11</text>

    <!-- Output tokens -->
    <g transform="translate(10, 144)">
      <rect width="42" height="18" rx="2" fill="#fee2e2" stroke="#EF4444" stroke-width="0.8"/>
      <text x="21" y="12" text-anchor="middle" class="mono" font-size="7.5" fill="#B91C1C">b_ply</text>
      <rect x="46" width="42" height="18" rx="2" fill="#fee2e2" stroke="#EF4444" stroke-width="0.8"/>
      <text x="67" y="12" text-anchor="middle" class="mono" font-size="7.5" fill="#B91C1C">b_ply</text>
      <rect x="92" width="42" height="18" rx="2" fill="#fef9c3" stroke="#CA8A04" stroke-width="0.8"/>
      <text x="113" y="12" text-anchor="middle" class="mono" font-size="7.5" fill="#854D0E">b_ball</text>
    </g>
    <text x="88" y="180" text-anchor="middle" class="mono-val" font-size="8.5">B = [u, v, w, h, conf]</text>
    <text x="88" y="196" text-anchor="middle" class="sublabel">22 players · ball · referees</text>

    <rect x="10" y="206" width="156" height="72" rx="3" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="0.8"/>
    <text x="88" y="224" text-anchor="middle" font-size="8" font-weight="600" fill="#1A2035">Backbone: CSPDarknet</text>
    <text x="88" y="238" text-anchor="middle" class="sublabel">P3 / P4 / P5 multi-scale</text>
    <text x="88" y="252" text-anchor="middle" class="sublabel">FPN feature pyramid fusion</text>
    <text x="88" y="266" text-anchor="middle" class="sublabel">Anchored BBox regression</text>
  </g>

  <!-- Arrow 1→2 -->
  <line x1="202" y1="213" x2="228" y2="213" stroke="#2D4E8A" stroke-width="1.5" marker-end="url(#arr)"/>

  <!-- STAGE 2: Tracking -->
  <g transform="translate(232, 68)">
    <text x="88" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#3A9E6E" letter-spacing="0.08em">STAGE 2</text>
    <rect width="176" height="290" rx="4" fill="#EDFAF4" stroke="#3A9E6E" stroke-width="1.3"/>
    <rect width="176" height="4" rx="2" fill="#3A9E6E"/>

    <text x="88" y="28" text-anchor="middle" class="label" font-size="11">MOT: ByteTrack</text>
    <text x="88" y="43" text-anchor="middle" class="sublabel">Persistent player identities</text>

    <!-- High/Low conf boxes -->
    <rect x="10" y="54" width="72" height="28" rx="2" fill="#DBEAFE" stroke="#2D4E8A" stroke-width="0.8"/>
    <text x="46" y="71" text-anchor="middle" font-size="8" font-weight="600" fill="#1E40AF">High Conf D_hi</text>
    <rect x="90" y="54" width="76" height="28" rx="2" fill="#F1F5F9" stroke="#CBD5E1" stroke-width="0.8"/>
    <text x="128" y="71" text-anchor="middle" font-size="8" fill="#475569">Low Conf D_lo</text>

    <!-- Kalman Update -->
    <rect x="10" y="94" width="156" height="36" rx="2" fill="#FFFFFF" stroke="#86EFAC" stroke-width="0.8"/>
    <text x="88" y="108" text-anchor="middle" class="mono" font-size="8.5" fill="#15803D">Kalman Filter Update</text>
    <text x="88" y="122" text-anchor="middle" class="mono" font-size="8" fill="#6B7280">x_t = F x_{t-1} + K Δz_t</text>

    <!-- Re-ID badge -->
    <rect x="10" y="142" width="156" height="24" rx="2" fill="#EFF6FF" stroke="#BFDBFE" stroke-width="0.8"/>
    <text x="88" y="156" text-anchor="middle" font-size="8.5" font-weight="600" fill="#1E40AF">Re-ID · Camera Cut Recovery</text>

    <!-- Tracklet output -->
    <text x="88" y="188" text-anchor="middle" class="sublabel">Output tracklets:</text>
    <rect x="10" y="196" width="156" height="20" rx="2" fill="#FFFFFF" stroke="#86EFAC" stroke-width="0.8"/>
    <text x="88" y="209" text-anchor="middle" class="mono" font-size="8" fill="#15803D">T₁, T₂, … T₂₂ with Re-ID lock</text>

    <rect x="10" y="224" width="156" height="54" rx="3" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="0.8"/>
    <text x="88" y="242" text-anchor="middle" font-size="8" font-weight="600" fill="#1A2035">Occlusion Handling</text>
    <text x="88" y="256" text-anchor="middle" class="sublabel">IoU + cosine Re-ID cost</text>
    <text x="88" y="270" text-anchor="middle" class="sublabel">Lost/recovered player tokens</text>
  </g>

  <!-- Arrow 2→3 -->
  <line x1="410" y1="213" x2="436" y2="213" stroke="#3A9E6E" stroke-width="1.5" marker-end="url(#arr-g)"/>

  <!-- STAGE 3: Homography -->
  <g transform="translate(440, 68)">
    <text x="88" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#CA8A04" letter-spacing="0.08em">STAGE 3</text>
    <rect width="176" height="290" rx="4" fill="#FEFCE8" stroke="#CA8A04" stroke-width="1.3"/>
    <rect width="176" height="4" rx="2" fill="#CA8A04"/>

    <text x="88" y="28" text-anchor="middle" class="label" font-size="11">Planar Homography</text>
    <text x="88" y="43" text-anchor="middle" class="sublabel">Image → Metric Pitch Projection</text>

    <!-- Matrix equation -->
    <rect x="10" y="52" width="156" height="36" rx="2" fill="#FFFFFF" stroke="#FEF08A" stroke-width="1"/>
    <text x="88" y="68" text-anchor="middle" class="mono" font-size="9" font-weight="600" fill="#713F12">s[X,Y,1]ᵀ = H·[u,v,1]ᵀ</text>
    <text x="88" y="82" text-anchor="middle" class="sublabel">H ∈ ℝ³ˣ³ · RANSAC keypoints</text>

    <!-- Warp diagram -->
    <g transform="translate(16, 100)">
      <!-- Camera trapezoid -->
      <polygon points="0,30 20,5 80,5 100,30" fill="#FEE2E2" stroke="#EF4444" stroke-width="1" stroke-dasharray="2 2"/>
      <text x="50" y="20" text-anchor="middle" font-size="7.5" fill="#991B1B">Camera (u,v)</text>
      <!-- H Arrow -->
      <path d="M 104 18 C 116 18, 116 54, 104 54" fill="none" stroke="#CA8A04" stroke-width="1.3" marker-end="url(#arr)"/>
      <text x="122" y="38" class="mono" font-size="9" font-weight="700" fill="#92400E">H</text>
      <!-- Metric rectangle -->
      <rect x="130" y="8" width="58" height="30" fill="#DCF5E7" stroke="#3A9E6E" stroke-width="1"/>
      <text x="159" y="25" text-anchor="middle" font-size="7.5" font-weight="600" fill="#14532D">Pitch (X,Y)</text>
    </g>

    <text x="88" y="188" text-anchor="middle" class="mono" font-size="8.5" fill="#3A9E6E">P_i(t) ∈ [0,105]×[0,68] m</text>

    <rect x="10" y="196" width="156" height="82" rx="3" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="0.8"/>
    <text x="88" y="214" text-anchor="middle" font-size="8" font-weight="600" fill="#1A2035">Keypoint Detection</text>
    <text x="88" y="228" text-anchor="middle" class="sublabel">Pitch line intersections</text>
    <text x="88" y="246" text-anchor="middle" font-size="8" font-weight="600" fill="#1A2035">Coordinate Mapping</text>
    <text x="88" y="260" text-anchor="middle" class="sublabel">Pixel → real metric (m)</text>
    <text x="88" y="274" text-anchor="middle" class="sublabel">Standard 105m × 68m pitch</text>
  </g>

  <!-- Arrow 3→4 -->
  <line x1="618" y1="213" x2="644" y2="213" stroke="#CA8A04" stroke-width="1.5" marker-end="url(#arr-r)"/>

  <!-- STAGE 4: Spatial Metrics -->
  <g transform="translate(648, 68)">
    <text x="74" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#E05C2D" letter-spacing="0.08em">STAGE 4</text>
    <rect width="148" height="290" rx="4" fill="#FEF4EE" stroke="#E05C2D" stroke-width="1.3"/>
    <rect width="148" height="4" rx="2" fill="#E05C2D"/>

    <text x="74" y="28" text-anchor="middle" class="label" font-size="11">Spatial Metrics</text>
    <text x="74" y="43" text-anchor="middle" class="sublabel">Tactical feature extraction</text>

    <!-- Mini top-down pitch -->
    <g transform="translate(12, 52)">
      <rect width="124" height="72" rx="2" fill="#15803D" stroke="#166534" stroke-width="1"/>
      <rect x="8" y="6" width="108" height="60" fill="none" stroke="#ffffff" stroke-width="0.7" opacity="0.8"/>
      <line x1="62" y1="6" x2="62" y2="66" stroke="#ffffff" stroke-width="0.7" opacity="0.8"/>
      <circle cx="62" cy="36" r="14" fill="none" stroke="#ffffff" stroke-width="0.7" opacity="0.8"/>
      <!-- Convex hull defenders -->
      <polygon points="20,22 35,16 50,30 45,56 22,60 14,42" fill="#EF4444" fill-opacity="0.25" stroke="#EF4444" stroke-width="1.3" stroke-dasharray="2 1.5"/>
      <circle cx="20" cy="22" r="2.5" fill="#EF4444" stroke="#fff" stroke-width="0.5"/>
      <circle cx="35" cy="16" r="2.5" fill="#EF4444" stroke="#fff" stroke-width="0.5"/>
      <circle cx="50" cy="30" r="2.5" fill="#EF4444" stroke="#fff" stroke-width="0.5"/>
      <circle cx="45" cy="56" r="2.5" fill="#EF4444" stroke="#fff" stroke-width="0.5"/>
      <circle cx="22" cy="60" r="2.5" fill="#EF4444" stroke="#fff" stroke-width="0.5"/>
      <circle cx="14" cy="42" r="2.5" fill="#EF4444" stroke="#fff" stroke-width="0.5"/>
      <!-- Ball + attacker + vector -->
      <circle cx="68" cy="48" r="2.5" fill="#3B82F6" stroke="#fff" stroke-width="0.5"/>
      <circle cx="70" cy="46" r="1.5" fill="#FBBF24" stroke="#000" stroke-width="0.4"/>
      <circle cx="102" cy="32" r="2.5" fill="#3B82F6" stroke="#fff" stroke-width="0.5"/>
      <line x1="71" y1="45" x2="100" y2="34" stroke="#FBBF24" stroke-width="1.2" stroke-dasharray="2 1.5" marker-end="url(#arr)"/>
    </g>

    <!-- Three feature readouts -->
    <rect x="10" y="136" width="128" height="22" rx="2" fill="#DBEAFE" stroke="#93C5FD" stroke-width="0.8"/>
    <text x="74" y="150" text-anchor="middle" font-size="8.5" font-weight="600" fill="#1E40AF">A_hull: Compactness m²</text>

    <rect x="10" y="162" width="128" height="22" rx="2" fill="#FEF9C3" stroke="#FCD34D" stroke-width="0.8"/>
    <text x="74" y="176" text-anchor="middle" font-size="8.5" font-weight="600" fill="#854D0E">v_trans: Pace m/s</text>

    <rect x="10" y="188" width="128" height="22" rx="2" fill="#DCFCE7" stroke="#86EFAC" stroke-width="0.8"/>
    <text x="74" y="202" text-anchor="middle" font-size="8.5" font-weight="600" fill="#15803D">ρ_box: Box congestion</text>

    <!-- Output token -->
    <rect x="10" y="222" width="128" height="28" rx="2" fill="#1A2035"/>
    <text x="74" y="235" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#60A5FA">x_vis ∈ ℝ⁶</text>
    <text x="74" y="247" text-anchor="middle" class="sublabel" fill="#94A3B8">Appended to model</text>

    <rect x="10" y="258" width="128" height="22" rx="2" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="0.8"/>
    <text x="74" y="270" text-anchor="middle" class="sublabel">Updated every 5 Hz frame</text>
  </g>
'''
    return wrap(content,
                "CV Pipeline: Broadcast Video → Metric Pitch Spatial Metrics",
                "4-stage vision stack transforming 1080p footage into 6 quantitative spatial-tactical features appended to the prediction model.")

# ═══════════════════════════════════════════════════════════════════════════════
# DIAGRAM 5: MatchOrdinalNet Architecture (Slide 5)
# Input → Bottleneck → Bifurcation → Dual Heads
# ═══════════════════════════════════════════════════════════════════════════════
def diag5_model_arch() -> str:
    content = '''
  <!-- INPUT COLUMN -->
  <g transform="translate(24, 68)">
    <text x="88" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#2D4E8A" letter-spacing="0.08em">INPUT</text>

    <!-- Tabular input -->
    <rect x="0" y="8" width="176" height="110" rx="4" fill="#EEF2FA" stroke="#2D4E8A" stroke-width="1.2"/>
    <rect x="0" y="8" width="176" height="4" rx="2" fill="#2D4E8A"/>
    <text x="88" y="30" text-anchor="middle" class="label" font-size="10.5">Tabular Features</text>
    <text x="88" y="44" text-anchor="middle" class="mono-val">x_tab ∈ ℝ⁶¹</text>
    <!-- mini token grid -->
    <g transform="translate(10, 54)">
      <rect width="36" height="16" rx="2" fill="#BFDBFE" stroke="#2D4E8A" stroke-width="0.7"/>
      <text x="18" y="11" text-anchor="middle" class="mono" font-size="7" fill="#1E40AF">Elo_H</text>
      <rect x="40" width="36" height="16" rx="2" fill="#BFDBFE" stroke="#2D4E8A" stroke-width="0.7"/>
      <text x="58" y="11" text-anchor="middle" class="mono" font-size="7" fill="#1E40AF">xG_5</text>
      <rect x="80" width="36" height="16" rx="2" fill="#BFDBFE" stroke="#2D4E8A" stroke-width="0.7"/>
      <text x="98" y="11" text-anchor="middle" class="mono" font-size="7" fill="#1E40AF">Rest</text>
      <rect x="120" width="36" height="16" rx="2" fill="#EFF6FF" stroke="#93C5FD" stroke-width="0.7"/>
      <text x="138" y="11" text-anchor="middle" class="mono" font-size="7" fill="#2D4E8A">...</text>
    </g>
    <text x="88" y="96" text-anchor="middle" class="sublabel">Elo · Form decay · Rest · xG · Z-scores</text>
    <text x="88" y="110" text-anchor="middle" class="sublabel">StandardScaler · expanding folds</text>

    <!-- Vision input -->
    <rect x="0" y="135" width="176" height="88" rx="4" fill="#EDFAF4" stroke="#3A9E6E" stroke-width="1.2"/>
    <rect x="0" y="135" width="176" height="4" rx="2" fill="#3A9E6E"/>
    <text x="88" y="158" text-anchor="middle" class="label" font-size="10.5">Spatial Vision</text>
    <text x="88" y="172" text-anchor="middle" class="mono-val" fill="#3A9E6E">x_vis ∈ ℝ⁶</text>
    <g transform="translate(10, 182)">
      <rect width="48" height="16" rx="2" fill="#BBF7D0" stroke="#3A9E6E" stroke-width="0.7"/>
      <text x="24" y="11" text-anchor="middle" class="mono" font-size="7" fill="#15803D">A_hull</text>
      <rect x="52" width="48" height="16" rx="2" fill="#BBF7D0" stroke="#3A9E6E" stroke-width="0.7"/>
      <text x="76" y="11" text-anchor="middle" class="mono" font-size="7" fill="#15803D">v_trans</text>
      <rect x="104" width="48" height="16" rx="2" fill="#BBF7D0" stroke="#3A9E6E" stroke-width="0.7"/>
      <text x="128" y="11" text-anchor="middle" class="mono" font-size="7" fill="#15803D">ρ_box</text>
    </g>
    <text x="88" y="218" text-anchor="middle" class="sublabel">From CV pipeline homography</text>
  </g>

  <!-- Arrows from inputs to fusion -->
  <line x1="202" y1="133" x2="240" y2="185" stroke="#2D4E8A" stroke-width="1.4" marker-end="url(#arr)"/>
  <line x1="202" y1="195" x2="240" y2="210" stroke="#3A9E6E" stroke-width="1.4" marker-end="url(#arr-g)"/>

  <!-- FUSION + BOTTLENECK -->
  <g transform="translate(248, 100)">
    <text x="88" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#7C5CBF" letter-spacing="0.08em">BACKBONE</text>

    <!-- Concatenation circle -->
    <circle cx="88" cy="32" r="16" fill="#FFFFFF" stroke="#475569" stroke-width="1.5"/>
    <line x1="78" y1="32" x2="98" y2="32" stroke="#0F172A" stroke-width="2"/>
    <line x1="88" y1="22" x2="88" y2="42" stroke="#0F172A" stroke-width="2"/>
    <text x="88" y="60" text-anchor="middle" class="mono" font-size="8.5" fill="#475569">e ∈ ℝ⁶⁷</text>

    <!-- Downward arrow -->
    <line x1="88" y1="68" x2="88" y2="86" stroke="#475569" stroke-width="1.3" marker-end="url(#arr-n)"/>

    <!-- Transformer block (dashed) -->
    <rect x="4" y="88" width="168" height="200" rx="4" fill="#F8FAFC" stroke="#475569" stroke-width="1.2" stroke-dasharray="4 3"/>
    <text x="88" y="106" text-anchor="middle" font-size="8.5" font-weight="700" fill="#475569">Transformer Bottleneck (×2)</text>

    <!-- Self-Attention block -->
    <rect x="14" y="112" width="148" height="72" rx="3" fill="#DCFCE7" stroke="#86EFAC" stroke-width="1"/>
    <text x="88" y="128" text-anchor="middle" font-size="9" font-weight="700" fill="#15803D">Self-Attention</text>
    <!-- Q K V boxes -->
    <rect x="20" y="136" width="20" height="22" rx="2" fill="#FFFFFF" stroke="#16A34A" stroke-width="1"/>
    <text x="30" y="150" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="#15803D">Q</text>
    <rect x="46" y="136" width="20" height="22" rx="2" fill="#FFFFFF" stroke="#16A34A" stroke-width="1"/>
    <text x="56" y="150" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="#15803D">K</text>
    <rect x="72" y="136" width="20" height="22" rx="2" fill="#FFFFFF" stroke="#16A34A" stroke-width="1"/>
    <text x="82" y="150" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="#15803D">V</text>
    <text x="116" y="147" font-size="7.5" fill="#15803D">→ h_attn ∈ ℝ⁶⁴</text>
    <text x="116" y="158" font-size="7.5" fill="#6B7280">4 heads, d_k=16</text>

    <!-- vertical connector -->
    <line x1="88" y1="186" x2="88" y2="198" stroke="#475569" stroke-width="1.2" marker-end="url(#arr-n)"/>

    <!-- FFN block -->
    <rect x="14" y="200" width="148" height="74" rx="3" fill="#EFF6FF" stroke="#93C5FD" stroke-width="1"/>
    <text x="88" y="216" text-anchor="middle" font-size="9" font-weight="700" fill="#1E40AF">Feed-Forward Bottleneck</text>
    <g transform="translate(18, 222)">
      <rect width="60" height="18" rx="2" fill="#FFFFFF" stroke="#60A5FA" stroke-width="0.8"/>
      <text x="30" y="12" text-anchor="middle" class="mono" font-size="7" fill="#1E40AF">Dense 64→32</text>
      <rect x="66" width="60" height="18" rx="2" fill="#FFFFFF" stroke="#60A5FA" stroke-width="0.8"/>
      <text x="96" y="12" text-anchor="middle" class="mono" font-size="7" fill="#1E40AF">LayerNorm</text>
    </g>
    <g transform="translate(18, 244)">
      <rect width="60" height="18" rx="2" fill="#FFFFFF" stroke="#60A5FA" stroke-width="0.8"/>
      <text x="30" y="12" text-anchor="middle" class="mono" font-size="7" fill="#1E40AF">GELU</text>
      <rect x="66" width="60" height="18" rx="2" fill="#FFFFFF" stroke="#60A5FA" stroke-width="0.8"/>
      <text x="96" y="12" text-anchor="middle" class="mono" font-size="7" fill="#1E40AF">Dropout 0.25</text>
    </g>

    <!-- Latent token z -->
    <rect x="30" y="278" width="116" height="20" rx="2" fill="#1A2035"/>
    <text x="88" y="291" text-anchor="middle" class="mono" font-size="9" font-weight="600" fill="#60A5FA">z ∈ ℝ³²</text>
  </g>

  <!-- Arrows from z to heads -->
  <line x1="418" y1="295" x2="478" y2="210" stroke="#E05C2D" stroke-width="1.5" marker-end="url(#arr-r)"/>
  <line x1="418" y1="310" x2="478" y2="345" stroke="#3A9E6E" stroke-width="1.5" marker-end="url(#arr-g)"/>

  <!-- HEAD 1: Outcome -->
  <g transform="translate(485, 100)">
    <text x="145" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#E05C2D" letter-spacing="0.08em">HEAD 1</text>
    <rect width="285" height="185" rx="4" fill="#FEF4EE" stroke="#E05C2D" stroke-width="1.2"/>
    <rect width="285" height="4" rx="2" fill="#E05C2D"/>

    <text x="142" y="24" text-anchor="middle" class="label" font-size="11">1X2 Outcome Probabilities</text>
    <text x="142" y="38" text-anchor="middle" class="sublabel">Linear(32→3) + Softmax(T*=1.053)</text>

    <!-- Horizontal probability bars -->
    <text x="10" y="62" class="mono" font-size="9" fill="#334155">P(Home) = 48.3%</text>
    <rect x="115" y="52" width="140" height="11" rx="1.5" fill="#E2E8F0"/>
    <rect x="115" y="52" width="68" height="11" rx="1.5" fill="#2D4E8A"/>
    <text x="262" y="62" font-size="8" fill="#6B7280">2.07</text>

    <text x="10" y="82" class="mono" font-size="9" font-weight="700" fill="#E05C2D">P(Draw)  = 26.5%</text>
    <rect x="115" y="72" width="140" height="11" rx="1.5" fill="#E2E8F0"/>
    <rect x="115" y="72" width="37" height="11" rx="1.5" fill="#E05C2D"/>
    <text x="262" y="82" class="mono" font-size="8" font-weight="700" fill="#E05C2D">× 1.70</text>

    <text x="10" y="102" class="mono" font-size="9" fill="#334155">P(Away) = 25.2%</text>
    <rect x="115" y="92" width="140" height="11" rx="1.5" fill="#E2E8F0"/>
    <rect x="115" y="92" width="35" height="11" rx="1.5" fill="#3A9E6E"/>
    <text x="262" y="102" font-size="8" fill="#6B7280">3.97</text>

    <line x1="10" y1="115" x2="274" y2="115" stroke="#FDBA74" stroke-width="0.8"/>
    <text x="10" y="133" class="mono" font-size="8.5" fill="#92400E">ℒ = −∑ y_k log(p̂_k) · Label smooth ε=0.05</text>
    <text x="10" y="152" font-size="8" fill="#6B7280">ECE reduced: 0.082 → 0.034</text>
    <text x="10" y="168" font-size="8" fill="#6B7280">Macro F1: 37.78% (beats market 36.52%)</text>
  </g>

  <!-- HEAD 2: Margin -->
  <g transform="translate(485, 305)">
    <text x="145" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#3A9E6E" letter-spacing="0.08em">HEAD 2</text>
    <rect width="285" height="110" rx="4" fill="#EDFAF4" stroke="#3A9E6E" stroke-width="1.2"/>
    <rect width="285" height="4" rx="2" fill="#3A9E6E"/>

    <text x="142" y="24" text-anchor="middle" class="label" font-size="11">Victory Margin Distribution</text>
    <text x="142" y="38" text-anchor="middle" class="sublabel">Linear(32→7) + Softmax</text>

    <!-- Histogram bars -->
    <g transform="translate(10, 46)">
      <!-- buckets: ≤-3, -2, -1, 0, +1, +2, ≥+3 -->
      <rect x="0" y="18" width="22" height="14" rx="1" fill="#99F6E4" stroke="#0D9488" stroke-width="0.7"/>
      <text x="11" y="40" text-anchor="middle" class="mono" font-size="7.5" fill="#134E4A">≤-3</text>

      <rect x="26" y="12" width="22" height="20" rx="1" fill="#99F6E4" stroke="#0D9488" stroke-width="0.7"/>
      <text x="37" y="40" text-anchor="middle" class="mono" font-size="7.5" fill="#134E4A">-2</text>

      <rect x="52" y="6" width="22" height="26" rx="1" fill="#99F6E4" stroke="#0D9488" stroke-width="0.7"/>
      <text x="63" y="40" text-anchor="middle" class="mono" font-size="7.5" fill="#134E4A">-1</text>

      <!-- 0 = Draw — highlighted -->
      <rect x="78" y="0" width="26" height="32" rx="1" fill="#FDE047" stroke="#CA8A04" stroke-width="1.2"/>
      <text x="91" y="40" text-anchor="middle" class="mono" font-size="8" font-weight="700" fill="#854D0E">0</text>

      <rect x="108" y="3" width="22" height="29" rx="1" fill="#99F6E4" stroke="#0D9488" stroke-width="0.7"/>
      <text x="119" y="40" text-anchor="middle" class="mono" font-size="7.5" fill="#134E4A">+1</text>

      <rect x="134" y="10" width="22" height="22" rx="1" fill="#99F6E4" stroke="#0D9488" stroke-width="0.7"/>
      <text x="145" y="40" text-anchor="middle" class="mono" font-size="7.5" fill="#134E4A">+2</text>

      <rect x="160" y="16" width="22" height="16" rx="1" fill="#99F6E4" stroke="#0D9488" stroke-width="0.7"/>
      <text x="171" y="40" text-anchor="middle" class="mono" font-size="7.5" fill="#134E4A">≥+3</text>
    </g>

    <text x="220" y="68" class="mono" font-size="8.5" font-weight="600" fill="#0F766E">ℒ_mar = −∑ y_m log(p̂_m)</text>
    <text x="220" y="84" font-size="8" fill="#15803D">Margin 0 ↔ Draw state coupling</text>
    <text x="220" y="100" class="mono" font-size="8.5" font-weight="700" fill="#0F172A">λ = 0.35 joint weight</text>
  </g>
'''
    return wrap(content,
                "MatchOrdinalNet: Multi-Task Ordinal Neural Architecture",
                "Shared bottleneck [ℝ⁶⁷ → ℝ⁶⁴ → ℝ³²] bifurcates into calibrated 1X2 outcome head and auxiliary 7-class ordinal margin head.")

# ═══════════════════════════════════════════════════════════════════════════════
# DIAGRAM 6: Calibration & Decision Theory (Slide 6)
# Reliability diagram + decision threshold alpha=1.70
# ═══════════════════════════════════════════════════════════════════════════════
def diag6_calibration() -> str:
    content = '''
  <!-- LEFT: Reliability Diagram -->
  <g transform="translate(24, 68)">
    <text x="200" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#2D4E8A" letter-spacing="0.08em">RELIABILITY DIAGRAM (ECE)</text>

    <!-- Axes -->
    <rect x="60" y="18" width="280" height="250" fill="#FFFFFF" stroke="#D4D8E0" stroke-width="1"/>
    <!-- Perfect calibration diagonal -->
    <line x1="60" y1="268" x2="340" y2="18" stroke="#D4D8E0" stroke-width="1.2" stroke-dasharray="4 3"/>
    <text x="300" y="12" font-size="8" fill="#9CA3AF">Perfect calibration</text>

    <!-- Y-axis labels -->
    <text x="52" y="272" text-anchor="end" font-size="8" fill="#6B7280">0</text>
    <text x="52" y="205" text-anchor="end" font-size="8" fill="#6B7280">0.25</text>
    <text x="52" y="143" text-anchor="end" font-size="8" fill="#6B7280">0.5</text>
    <text x="52" y="80" text-anchor="end" font-size="8" fill="#6B7280">0.75</text>
    <text x="52" y="22" text-anchor="end" font-size="8" fill="#6B7280">1.0</text>

    <!-- X-axis labels -->
    <text x="60" y="284" text-anchor="middle" font-size="8" fill="#6B7280">0</text>
    <text x="130" y="284" text-anchor="middle" font-size="8" fill="#6B7280">0.25</text>
    <text x="200" y="284" text-anchor="middle" font-size="8" fill="#6B7280">0.5</text>
    <text x="270" y="284" text-anchor="middle" font-size="8" fill="#6B7280">0.75</text>
    <text x="340" y="284" text-anchor="middle" font-size="8" fill="#6B7280">1.0</text>

    <!-- Grid lines -->
    <line x1="60" y1="205" x2="340" y2="205" stroke="#F1F5F9" stroke-width="0.8"/>
    <line x1="60" y1="143" x2="340" y2="143" stroke="#F1F5F9" stroke-width="0.8"/>
    <line x1="60" y1="80" x2="340" y2="80" stroke="#F1F5F9" stroke-width="0.8"/>
    <line x1="130" y1="18" x2="130" y2="268" stroke="#F1F5F9" stroke-width="0.8"/>
    <line x1="200" y1="18" x2="200" y2="268" stroke="#F1F5F9" stroke-width="0.8"/>
    <line x1="270" y1="18" x2="270" y2="268" stroke="#F1F5F9" stroke-width="0.8"/>

    <!-- Raw model bars (overconfident) — bars at 5 mean conf bins, slightly above diagonal -->
    <!-- bin 0.1: conf bar -->
    <rect x="66" y="248" width="28" height="16" fill="#E05C2D" fill-opacity="0.6" stroke="#E05C2D" stroke-width="0.8"/>
    <rect x="100" y="218" width="28" height="46" fill="#E05C2D" fill-opacity="0.6" stroke="#E05C2D" stroke-width="0.8"/>
    <rect x="134" y="170" width="28" height="70" fill="#E05C2D" fill-opacity="0.6" stroke="#E05C2D" stroke-width="0.8"/>
    <rect x="168" y="138" width="28" height="100" fill="#E05C2D" fill-opacity="0.6" stroke="#E05C2D" stroke-width="0.8"/>
    <rect x="202" y="90" width="28" height="130" fill="#E05C2D" fill-opacity="0.6" stroke="#E05C2D" stroke-width="0.8"/>
    <rect x="236" y="52" width="28" height="148" fill="#E05C2D" fill-opacity="0.6" stroke="#E05C2D" stroke-width="0.8"/>
    <rect x="270" y="28" width="28" height="172" fill="#E05C2D" fill-opacity="0.6" stroke="#E05C2D" stroke-width="0.8"/>

    <!-- Calibrated model bars (closer to diagonal) — overlay in navy -->
    <rect x="66" y="252" width="28" height="12" fill="#2D4E8A" fill-opacity="0.85" stroke="#2D4E8A" stroke-width="0.8"/>
    <rect x="100" y="228" width="28" height="36" fill="#2D4E8A" fill-opacity="0.85" stroke="#2D4E8A" stroke-width="0.8"/>
    <rect x="134" y="180" width="28" height="60" fill="#2D4E8A" fill-opacity="0.85" stroke="#2D4E8A" stroke-width="0.8"/>
    <rect x="168" y="148" width="28" height="90" fill="#2D4E8A" fill-opacity="0.85" stroke="#2D4E8A" stroke-width="0.8"/>
    <rect x="202" y="112" width="28" height="118" fill="#2D4E8A" fill-opacity="0.85" stroke="#2D4E8A" stroke-width="0.8"/>
    <rect x="236" y="72" width="28" height="128" fill="#2D4E8A" fill-opacity="0.85" stroke="#2D4E8A" stroke-width="0.8"/>
    <rect x="270" y="40" width="28" height="162" fill="#2D4E8A" fill-opacity="0.85" stroke="#2D4E8A" stroke-width="0.8"/>

    <!-- Legend -->
    <rect x="64" y="295" width="10" height="10" fill="#E05C2D" fill-opacity="0.6"/>
    <text x="78" y="304" font-size="8.5" fill="#6B7280">Raw (ECE = 0.082)</text>
    <rect x="180" y="295" width="10" height="10" fill="#2D4E8A" fill-opacity="0.85"/>
    <text x="194" y="304" font-size="8.5" fill="#6B7280">Calibrated T*=1.053 (ECE = 0.034)</text>

    <!-- Axis titles -->
    <text x="200" y="316" text-anchor="middle" font-size="8.5" fill="#6B7280">Mean Predicted Probability</text>
    <text x="28" y="155" text-anchor="middle" font-size="8.5" fill="#6B7280" transform="rotate(-90 28 155)">Empirical Fraction Correct</text>
  </g>

  <!-- RIGHT: Decision Threshold & Output -->
  <g transform="translate(460, 68)">
    <text x="155" y="0" text-anchor="middle" font-size="9" font-weight="700" fill="#E05C2D" letter-spacing="0.08em">DRAW THRESHOLDING (α = 1.70)</text>

    <!-- Ensemble probabilities box -->
    <rect x="55" y="14" width="200" height="60" rx="4" fill="#1A2035" stroke="#2D4E8A" stroke-width="1.2"/>
    <text x="155" y="34" text-anchor="middle" font-size="10" font-weight="600" fill="#FFFFFF">Calibrated Probabilities</text>
    <text x="155" y="52" text-anchor="middle" class="mono" font-size="9" fill="#60A5FA">[P(H), P(D), P(A)]</text>
    <text x="155" y="66" text-anchor="middle" class="sublabel" fill="#94A3B8">Temperature scaled: T* = 1.053</text>

    <!-- Arrow down -->
    <line x1="155" y1="76" x2="155" y2="96" stroke="#6B7280" stroke-width="1.3" marker-end="url(#arr-n)"/>

    <!-- Decision rule box -->
    <rect x="20" y="98" width="270" height="52" rx="4" fill="#FEF4EE" stroke="#E05C2D" stroke-width="1.3"/>
    <text x="155" y="118" text-anchor="middle" class="label" font-size="11">Decision Rule</text>
    <text x="155" y="136" text-anchor="middle" class="mono" font-size="10" fill="#E05C2D">ŷ = argmax[P(H), 1.70·P(D), P(A)]</text>

    <!-- Two outputs side by side -->
    <!-- left: calibrated probs -->
    <rect x="10" y="168" width="138" height="100" rx="3" fill="#EDFAF4" stroke="#3A9E6E" stroke-width="1.2"/>
    <rect x="10" y="168" width="138" height="4" rx="1" fill="#3A9E6E"/>
    <text x="79" y="186" text-anchor="middle" font-size="9.5" font-weight="700" fill="#15803D">Probabilities Output</text>
    <text x="79" y="200" text-anchor="middle" font-size="8.5" fill="#6B7280">Unbiased · fair odds</text>
    <text x="79" y="218" text-anchor="middle" class="mono" font-size="8.5" fill="#15803D">ECE = 0.034</text>
    <text x="79" y="234" text-anchor="middle" font-size="8.5" fill="#6B7280">Risk analysis</text>
    <text x="79" y="250" text-anchor="middle" font-size="8.5" fill="#6B7280">Tactical probability</text>

    <!-- right: decision output -->
    <rect x="158" y="168" width="138" height="100" rx="3" fill="#FEF4EE" stroke="#E05C2D" stroke-width="1.2"/>
    <rect x="158" y="168" width="138" height="4" rx="1" fill="#E05C2D"/>
    <text x="227" y="186" text-anchor="middle" font-size="9.5" font-weight="700" fill="#E05C2D">Discrete Decision</text>
    <text x="227" y="200" text-anchor="middle" font-size="8.5" fill="#6B7280">Draws recovered</text>
    <text x="227" y="218" text-anchor="middle" class="mono" font-size="8.5" fill="#E05C2D">F1 = 37.78%</text>
    <text x="227" y="234" text-anchor="middle" font-size="8.5" fill="#6B7280">Draw recall: 16-20%</text>
    <text x="227" y="250" text-anchor="middle" font-size="8.5" fill="#6B7280">vs. 0% naive argmax</text>

    <!-- Connecting lines from decision rule to both outputs -->
    <line x1="108" y1="150" x2="79" y2="166" stroke="#3A9E6E" stroke-width="1.2" marker-end="url(#arr-g)"/>
    <line x1="202" y1="150" x2="227" y2="166" stroke="#E05C2D" stroke-width="1.2" marker-end="url(#arr-r)"/>

    <!-- Bottom ECE comparison bar -->
    <rect x="10" y="278" width="286" height="70" rx="3" fill="#1A2035"/>
    <text x="143" y="294" text-anchor="middle" font-size="8.5" font-weight="600" fill="#FFFFFF">ECE Benchmark Comparison</text>
    <text x="14" y="314" font-size="8.5" fill="#94A3B8">Raw model:</text>
    <rect x="90" y="305" width="82" height="10" rx="2" fill="#E05C2D" fill-opacity="0.7"/>
    <text x="178" y="314" class="mono" font-size="8.5" fill="#FCA5A5">0.082</text>
    <text x="14" y="333" font-size="8.5" fill="#94A3B8">Bet365 odds:</text>
    <rect x="90" y="324" width="49" height="10" rx="2" fill="#CA8A04" fill-opacity="0.7"/>
    <text x="145" y="333" class="mono" font-size="8.5" fill="#FCD34D">0.049</text>
    <text x="14" y="352" font-size="8.5" fill="#94A3B8">Our calibrated:</text>
    <rect x="90" y="343" width="34" height="10" rx="2" fill="#3A9E6E"/>
    <text x="130" y="352" class="mono" font-size="8.5" fill="#86EFAC">0.034 ✓</text>
  </g>
'''
    return wrap(content,
                "Calibration & Decision Theory: Temperature Scaling + Draw Thresholding",
                "Post-hoc temperature scaling cuts ECE from 0.082 to 0.034 (beats market 0.049). Draw multiplier α=1.70 recovers draw recall from 0% to 16–20%.")

# ═══════════════════════════════════════════════════════════════════════════════
# DIAGRAM 7: Milestone Timeline / Gantt (Slide 7)
# ═══════════════════════════════════════════════════════════════════════════════
def diag7_roadmap() -> str:
    content = '''
  <!-- Benchmark results table at top -->
  <g transform="translate(24, 62)">
    <rect width="752" height="70" rx="4" fill="#1A2035" stroke="#2D4E8A" stroke-width="1.2"/>
    <text x="376" y="20" text-anchor="middle" font-size="10" font-weight="700" fill="#FFFFFF">Proof-of-Concept Benchmark: 2,320 Premier League Fixtures (2020/21 – 2025/26)</text>
    
    <!-- table -->
    <line x1="20" y1="26" x2="732" y2="26" stroke="#2D4E8A" stroke-width="0.8"/>
    
    <!-- Col headers -->
    <text x="100" y="38" text-anchor="middle" font-size="8.5" font-weight="600" fill="#94A3B8">Metric</text>
    <text x="300" y="38" text-anchor="middle" font-size="8.5" font-weight="600" fill="#94A3B8">Simple Baseline</text>
    <text x="470" y="38" text-anchor="middle" font-size="8.5" font-weight="600" fill="#94A3B8">Our Ensemble</text>
    <text x="630" y="38" text-anchor="middle" font-size="8.5" font-weight="600" fill="#94A3B8">Market (Bet365)</text>
    
    <line x1="20" y1="42" x2="732" y2="42" stroke="#2D4E8A" stroke-width="0.5"/>
    
    <text x="100" y="55" text-anchor="middle" font-size="8.5" fill="#E2E8F0">Log Loss</text>
    <text x="300" y="55" text-anchor="middle" class="mono" font-size="8.5" fill="#94A3B8">1.1122</text>
    <text x="470" y="55" text-anchor="middle" class="mono" font-size="9" font-weight="700" fill="#86EFAC">1.0426 ↑</text>
    <text x="630" y="55" text-anchor="middle" class="mono" font-size="8.5" fill="#60A5FA">1.0185</text>

    <text x="100" y="56" text-anchor="middle" font-size="8.5" fill="#E2E8F0">ECE</text>
    <text x="300" y="56" text-anchor="middle" class="mono" font-size="8.5" fill="#94A3B8">0.0821</text>
    <text x="470" y="56" text-anchor="middle" class="mono" font-size="9" font-weight="700" fill="#86EFAC">0.0343 ★</text>
    <text x="630" y="56" text-anchor="middle" class="mono" font-size="8.5" fill="#60A5FA">0.0490</text>

    <text x="100" y="57" text-anchor="middle" font-size="8.5" fill="#E2E8F0">Macro F1</text>
    <text x="300" y="57" text-anchor="middle" class="mono" font-size="8.5" fill="#94A3B8">34.66%</text>
    <text x="470" y="57" text-anchor="middle" class="mono" font-size="9" font-weight="700" fill="#86EFAC">37.78% ★</text>
    <text x="630" y="57" text-anchor="middle" class="mono" font-size="8.5" fill="#60A5FA">36.52%</text>
  </g>

  <!-- Gantt Timeline -->
  <g transform="translate(24, 148)">
    <text x="0" y="0" font-size="9" font-weight="700" fill="#6B7280" letter-spacing="0.05em">SEMESTER MILESTONE TIMELINE</text>
    
    <!-- Month headers -->
    <g transform="translate(0, 14)">
      <rect x="168" width="148" height="22" rx="2" fill="#EEF2FA" stroke="#D4D8E0"/>
      <text x="242" y="15" text-anchor="middle" font-size="9" font-weight="600" fill="#2D4E8A">Month 1</text>
      
      <rect x="320" width="148" height="22" rx="2" fill="#EEF2FA" stroke="#D4D8E0"/>
      <text x="394" y="15" text-anchor="middle" font-size="9" font-weight="600" fill="#2D4E8A">Month 2</text>
      
      <rect x="472" width="148" height="22" rx="2" fill="#EEF2FA" stroke="#D4D8E0"/>
      <text x="546" y="15" text-anchor="middle" font-size="9" font-weight="600" fill="#2D4E8A">Month 3</text>
      
      <rect x="624" width="128" height="22" rx="2" fill="#EEF2FA" stroke="#D4D8E0"/>
      <text x="688" y="15" text-anchor="middle" font-size="9" font-weight="600" fill="#2D4E8A">Month 4</text>
    </g>

    <!-- Milestone rows -->
    <!-- M1: Data & Baseline (Done) -->
    <g transform="translate(0, 52)">
      <rect x="0" y="0" width="160" height="44" rx="2" fill="#F8FAFC"/>
      <text x="8" y="16" font-size="9" font-weight="700" fill="#3A9E6E">M1 · DONE ✓</text>
      <text x="8" y="30" font-size="8" fill="#6B7280">Data &amp; Baseline</text>
      <text x="8" y="43" font-size="8" fill="#6B7280">Models</text>
      
      <rect x="168" y="6" width="148" height="32" rx="3" fill="#3A9E6E"/>
      <text x="242" y="20" text-anchor="middle" font-size="9" font-weight="600" fill="#FFFFFF">Relational Schema</text>
      <text x="242" y="32" text-anchor="middle" font-size="8" fill="#D1FAE5">SQLite · Feature Store · GBDTs</text>
    </g>

    <!-- M2: CV Pipeline (Active) -->
    <g transform="translate(0, 110)">
      <rect x="0" y="0" width="160" height="44" rx="2" fill="#F8FAFC"/>
      <text x="8" y="16" font-size="9" font-weight="700" fill="#E05C2D">M2 · ACTIVE ▶</text>
      <text x="8" y="30" font-size="8" fill="#6B7280">CV Pipeline</text>
      <text x="8" y="43" font-size="8" fill="#6B7280">Integration</text>
      
      <rect x="320" y="6" width="148" height="32" rx="3" fill="#E05C2D" fill-opacity="0.85"/>
      <text x="394" y="20" text-anchor="middle" font-size="9" font-weight="600" fill="#FFFFFF">YOLOv8 · ByteTrack</text>
      <text x="394" y="32" text-anchor="middle" font-size="8" fill="#FED7AA">Pitch Homography · Tracking</text>
    </g>

    <!-- M3: Multi-Modal Fusion (Upcoming) -->
    <g transform="translate(0, 168)">
      <rect x="0" y="0" width="160" height="44" rx="2" fill="#F8FAFC"/>
      <text x="8" y="16" font-size="9" font-weight="600" fill="#6B7280">M3 · UPCOMING</text>
      <text x="8" y="30" font-size="8" fill="#6B7280">Multi-Modal</text>
      <text x="8" y="43" font-size="8" fill="#6B7280">Fusion</text>
      
      <rect x="472" y="6" width="148" height="32" rx="3" fill="#7C5CBF" fill-opacity="0.7"/>
      <text x="546" y="20" text-anchor="middle" font-size="9" font-weight="600" fill="#FFFFFF">Feature Fusion · Ablation</text>
      <text x="546" y="32" text-anchor="middle" font-size="8" fill="#E9D5FF">Vision + Tabular joint model</text>
    </g>

    <!-- M4: Final Deployment (Future) -->
    <g transform="translate(0, 226)">
      <rect x="0" y="0" width="160" height="44" rx="2" fill="#F8FAFC"/>
      <text x="8" y="16" font-size="9" font-weight="600" fill="#6B7280">M4 · FINAL</text>
      <text x="8" y="30" font-size="8" fill="#6B7280">Dashboard</text>
      <text x="8" y="43" font-size="8" fill="#6B7280">&amp; Defence</text>
      
      <rect x="624" y="6" width="128" height="32" rx="3" fill="#2D4E8A" fill-opacity="0.7"/>
      <text x="688" y="20" text-anchor="middle" font-size="9" font-weight="600" fill="#FFFFFF">FastAPI · Dashboard</text>
      <text x="688" y="32" text-anchor="middle" font-size="8" fill="#BFDBFE">Live Match Eval · Defence</text>
    </g>
  </g>
'''
    return wrap(content,
                "Proof-of-Concept Results & Semester Milestone Roadmap",
                "Baseline calibrated ensemble outperforms market odds on ECE. Four-milestone roadmap through full multi-modal deployment.")

# ═══════════════════════════════════════════════════════════════════════════════
# WRITE ALL 7 SVG FILES
# ═══════════════════════════════════════════════════════════════════════════════
def main():
    diagrams = [
        ("s1_system_overview.svg",    diag1_system_overview),
        ("s2_walk_forward.svg",       diag2_walk_forward),
        ("s3_feature_taxonomy.svg",   diag3_feature_taxonomy),
        ("s4_cv_pipeline.svg",        diag4_cv_pipeline),
        ("s5_model_architecture.svg", diag5_model_arch),
        ("s6_calibration.svg",        diag6_calibration),
        ("s7_roadmap.svg",            diag7_roadmap),
    ]
    for (fname, fn) in diagrams:
        path = OUT / fname
        with open(path, "w", encoding="utf-8") as f:
            f.write(fn())
        print(f"  ✓ {path}")

if __name__ == "__main__":
    main()
