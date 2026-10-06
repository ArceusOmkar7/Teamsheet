r"""
scripts/generate_paper_diagrams.py
==================================
Publication-grade SVG architecture diagrams matching top-tier CV/AI research papers (CVPR, ICCV, NeurIPS).
Directly modeled on the user-provided reference figures:
  - Fig 1: Computer Vision & Spatial-Tactical Feature Extraction Pipeline
  - Fig 2: Multi-Modal Multi-Task Match Prediction Architecture (MatchOrdinalNet)

Features:
  - 100% clean Unicode typography (no raw uncompiled LaTeX strings like \frac or \mathcal in SVG).
  - Exact geometric alignment and ample whitespace (zero overlapping text, zero border overflows).
  - Authentic research paper aesthetic: pastel fills, crisp outlines, vector primitives.
"""

from pathlib import Path

DIAGRAMS_DIR = Path("docs/diagrams")
DIAGRAMS_DIR.mkdir(parents=True, exist_ok=True)

def generate_paper_fig1() -> str:
    """
    Fig 1: CV & Spatial-Tactical Feature Extraction Pipeline.
    Clean horizontal research-paper layout without boxed card flowcharts.
    """
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1320 620" width="100%" height="100%">
  <defs>
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Crimson+Pro:ital,wght@0,400;0,600;0,700;1,400;1,600&amp;family=Inter:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;500;600&amp;display=swap');
      text { font-family: 'Inter', system-ui, -apple-system, sans-serif; }
      .serif { font-family: 'Crimson Pro', 'Times New Roman', serif; }
      .mono { font-family: 'JetBrains Mono', monospace; }
      .title { font-size: 16px; font-weight: 700; fill: #0f172a; }
      .subtitle { font-family: 'Crimson Pro', serif; font-size: 13px; font-weight: 400; fill: #475569; font-style: italic; }
      .stage-title { font-size: 11px; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; fill: #475569; }
      .block-title { font-size: 11.5px; font-weight: 600; fill: #0f172a; }
      .math-lbl { font-family: 'Crimson Pro', serif; font-style: italic; font-size: 13px; fill: #0f172a; }
    </style>

    <marker id="arr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#475569" />
    </marker>
    <marker id="arr-green" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#16a34a" />
    </marker>
    <marker id="arr-amber" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#d97706" />
    </marker>
  </defs>

  <!-- Clean Academic White Canvas -->
  <rect width="1320" height="620" fill="#ffffff" />
  
  <!-- Outer Canvas Border -->
  <rect x="14" y="14" width="1292" height="592" rx="4" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2" />

  <!-- Top Title Header -->
  <text x="35" y="42" class="title">Figure 1: Spatial-Tactical Computer Vision Pipeline &amp; Metric Pitch Homography</text>
  <text x="35" y="60" class="subtitle">End-to-end transformation of single-camera broadcast video into metric 2D tracking coordinates and tactical spatial priors.</text>
  <line x1="35" y1="72" x2="1285" y2="72" stroke="#e2e8f0" stroke-width="1.2" />

  <!-- ========================================================================= -->
  <!-- 1. BROADCAST VIDEO INPUT                                                  -->
  <!-- ========================================================================= -->
  <g transform="translate(35, 95)">
    <text x="0" y="0" class="stage-title">1. Broadcast Stream</text>
    
    <!-- Video Frame Thumbnail -->
    <g transform="translate(0, 15)">
      <rect width="155" height="100" rx="3" fill="#15803d" stroke="#166534" stroke-width="1.2" />
      
      <!-- Grass bands -->
      <rect x="0" y="0" width="31" height="100" fill="#166534" opacity="0.3" />
      <rect x="62" y="0" width="31" height="100" fill="#166534" opacity="0.3" />
      <rect x="124" y="0" width="31" height="100" fill="#166534" opacity="0.3" />

      <!-- Perspective pitch lines -->
      <path d="M 12 90 L 32 18 L 123 18 L 143 90 Z" fill="none" stroke="#ffffff" stroke-width="0.9" opacity="0.75" />
      <line x1="77" y1="18" x2="77" y2="90" stroke="#ffffff" stroke-width="0.8" opacity="0.75" />
      <ellipse cx="77" cy="52" rx="15" ry="8" fill="none" stroke="#ffffff" stroke-width="0.8" opacity="0.75" />

      <!-- Player bounding boxes -->
      <!-- Red Defenders -->
      <rect x="40" y="36" width="9" height="18" fill="#ef4444" fill-opacity="0.3" stroke="#ef4444" stroke-width="1" />
      <circle cx="44.5" cy="36" r="1.5" fill="#ef4444" />
      <rect x="54" y="48" width="9" height="18" fill="#ef4444" fill-opacity="0.3" stroke="#ef4444" stroke-width="1" />
      <circle cx="58.5" cy="48" r="1.5" fill="#ef4444" />
      <!-- Blue Attackers -->
      <rect x="90" y="40" width="9" height="18" fill="#3b82f6" fill-opacity="0.3" stroke="#3b82f6" stroke-width="1" />
      <circle cx="94.5" cy="40" r="1.5" fill="#3b82f6" />
      <rect x="110" y="55" width="9" height="18" fill="#3b82f6" fill-opacity="0.3" stroke="#3b82f6" stroke-width="1" />
      <circle cx="114.5" cy="55" r="1.5" fill="#3b82f6" />
      <!-- Ball -->
      <circle cx="80" cy="58" r="2.8" fill="#facc15" stroke="#000" stroke-width="0.6" />

      <!-- Frame badge -->
      <rect x="4" y="4" width="74" height="14" rx="2" fill="#000000" fill-opacity="0.7" />
      <text x="8" y="14" font-size="8.5" font-weight="600" fill="#ffffff">1080p @ 25 fps</text>
    </g>

    <text x="77" y="132" text-anchor="middle" font-size="10.5" font-weight="500" fill="#334155">Input Frame I_t</text>
    <text x="77" y="146" text-anchor="middle" class="mono" font-size="9" fill="#64748b">1920 × 1080 × 3</text>
  </g>

  <!-- Arrow to Feature Extraction -->
  <line x1="200" y1="160" x2="225" y2="160" stroke="#475569" stroke-width="1.3" marker-end="url(#arr)" />

  <!-- ========================================================================= -->
  <!-- 2. HIERARCHICAL FEATURE EXTRACTION (TRAPEZOID + ISOMETRIC SLICES)         -->
  <!-- ========================================================================= -->
  <g transform="translate(230, 95)">
    <text x="25" y="0" class="stage-title">2. Feature Extraction &amp; Detection</text>

    <!-- Trapezoidal Feature Funnel (like Reference 1 Image Encoder) -->
    <g transform="translate(0, 18)">
      <polygon points="0,12 60,26 60,80 0,94" fill="#dcfce7" stroke="#16a34a" stroke-width="1.2" />
      <text x="28" y="50" text-anchor="middle" font-size="9.5" font-weight="700" fill="#15803d">YOLOv8</text>
      <text x="28" y="62" text-anchor="middle" font-size="8" font-weight="500" fill="#166534">Backbone</text>
    </g>

    <!-- Small Arrow to Slices -->
    <line x1="64" y1="71" x2="80" y2="71" stroke="#475569" stroke-width="1.2" marker-end="url(#arr)" />

    <!-- 2.5D Isometric Feature Slices (like Reference 2 Middle Panel) -->
    <g transform="translate(84, 8)">
      <!-- Slice 1: P3 (Blue parallelogram) -->
      <polygon points="5,28 26,12 26,84 5,100" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.2" />
      <text x="15" y="112" text-anchor="middle" class="mono" font-size="8" fill="#1d4ed8">P3</text>

      <!-- Receptive Field Box on Slice 1 -->
      <rect x="11" y="40" width="6" height="6" fill="#ef4444" fill-opacity="0.3" stroke="#ef4444" stroke-width="0.8" />
      <!-- Projection Lines to Slice 2 -->
      <line x1="17" y1="40" x2="44" y2="35" stroke="#ef4444" stroke-width="0.8" stroke-dasharray="2 2" />
      <line x1="17" y1="46" x2="44" y2="41" stroke="#ef4444" stroke-width="0.8" stroke-dasharray="2 2" />

      <!-- Slice 2: P4 (Green parallelogram) -->
      <polygon points="38,22 56,8 56,68 38,82" fill="#f0fdf4" stroke="#16a34a" stroke-width="1.2" />
      <text x="47" y="94" text-anchor="middle" class="mono" font-size="8" fill="#15803d">P4</text>

      <!-- Receptive Field Box on Slice 2 -->
      <rect x="44" y="35" width="5" height="5" fill="#ef4444" fill-opacity="0.3" stroke="#ef4444" stroke-width="0.8" />
      <!-- Projection Lines to Slice 3 -->
      <line x1="49" y1="35" x2="74" y2="30" stroke="#ef4444" stroke-width="0.8" stroke-dasharray="2 2" />
      <line x1="49" y1="40" x2="74" y2="35" stroke="#ef4444" stroke-width="0.8" stroke-dasharray="2 2" />

      <!-- Slice 3: P5 (Orange parallelogram) -->
      <polygon points="68,16 84,4 84,52 68,64" fill="#fff7ed" stroke="#ea580c" stroke-width="1.2" />
      <text x="76" y="75" text-anchor="middle" class="mono" font-size="8" fill="#c2410c">P5</text>
    </g>

    <!-- Downward Arrow from Feature Maps to Detection Tokens -->
    <path d="M 132 130 L 132 152" fill="none" stroke="#475569" stroke-width="1.2" marker-end="url(#arr)" />

    <!-- Detection Tokens Grid (like Reference 2 Top Panel) -->
    <g transform="translate(0, 160)">
      <text x="0" y="10" font-size="10" font-weight="600" fill="#1e293b">Detection Tokens (Bounding Boxes):</text>
      
      <!-- Token Row: 22 players + ball -->
      <g transform="translate(0, 18)">
        <!-- Box token 1 -->
        <rect width="36" height="20" rx="2" fill="#fee2e2" stroke="#ef4444" stroke-width="1" />
        <text x="18" y="13" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#b91c1c">b₁</text>
        <!-- Box token 2 -->
        <rect x="40" width="36" height="20" rx="2" fill="#fee2e2" stroke="#ef4444" stroke-width="1" />
        <text x="58" y="13" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#b91c1c">b₂</text>
        <!-- Dots -->
        <rect x="80" width="20" height="20" rx="2" fill="#f1f5f9" stroke="#cbd5e1" stroke-width="0.8" />
        <text x="90" y="13" text-anchor="middle" class="mono" font-size="8.5" fill="#64748b">...</text>
        <!-- Box token 22 -->
        <rect x="104" width="38" height="20" rx="2" fill="#fee2e2" stroke="#ef4444" stroke-width="1" />
        <text x="123" y="13" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#b91c1c">b₂₂</text>
        <!-- Ball token -->
        <rect x="146" width="44" height="20" rx="2" fill="#fef9c3" stroke="#ca8a04" stroke-width="1" />
        <text x="168" y="13" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#854d0e">b_ball</text>
      </g>

      <text x="0" y="52" class="mono" font-size="8.5" fill="#64748b">B_i = [u_i, v_i, w_i, h_i, conf]</text>
    </g>
  </g>

  <!-- Arrow to Tracking & Homography -->
  <line x1="432" y1="160" x2="458" y2="160" stroke="#475569" stroke-width="1.3" marker-end="url(#arr)" />

  <!-- ========================================================================= -->
  <!-- 3. MOT (BYTETRACK) & PLANAR HOMOGRAPHY WARP                               -->
  <!-- ========================================================================= -->
  <g transform="translate(465, 95)">
    <text x="20" y="0" class="stage-title">3. Tracking &amp; Planar Homography</text>

    <!-- ByteTrack Association Block -->
    <g transform="translate(0, 15)">
      <rect width="210" height="105" rx="3" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2" />
      <text x="10" y="18" class="block-title">ByteTrack Motion Association</text>

      <!-- Two score thresholds visual -->
      <g transform="translate(10, 26)">
        <rect width="90" height="22" rx="2" fill="#eff6ff" stroke="#bfdbfe" />
        <text x="45" y="14" text-anchor="middle" font-size="8.5" font-weight="600" fill="#1e40af">High Conf (D_high)</text>

        <rect x="96" width="90" height="22" rx="2" fill="#f8fafc" stroke="#e2e8f0" />
        <text x="141" y="14" text-anchor="middle" font-size="8.5" fill="#475569">Low Conf (D_low)</text>
      </g>

      <!-- Kalman update line -->
      <g transform="translate(10, 52)">
        <rect width="186" height="22" rx="2" fill="#f0fdf4" stroke="#86efac" />
        <text x="93" y="14" text-anchor="middle" class="mono" font-size="8.5" fill="#166534">x_t = F x_{t-1} + K(z_t - H F x_{t-1})</text>
      </g>

      <text x="10" y="92" font-size="8.5" fill="#475569">Continuous Tracks: { T₁, ..., T₂₂ } with Re-ID</text>
    </g>

    <!-- Downward Arrow to Homography -->
    <path d="M 105 125 L 105 142" fill="none" stroke="#475569" stroke-width="1.2" marker-end="url(#arr)" />

    <!-- Planar Homography Warp (H Matrix) -->
    <g transform="translate(0, 146)">
      <rect width="210" height="115" rx="3" fill="#fffbeb" stroke="#fcd34d" stroke-width="1.2" />
      <text x="10" y="18" class="block-title" fill="#92400e">Planar Homography Calibration (H)</text>

      <!-- Math Equation -->
      <g transform="translate(10, 24)">
        <rect width="190" height="30" rx="2" fill="#ffffff" stroke="#fef08a" />
        <text x="95" y="16" text-anchor="middle" class="mono" font-size="9.5" font-weight="600" fill="#713f12">
          s · [X, Y, 1]ᵀ = H · [u, v, 1]ᵀ
        </text>
        <text x="95" y="26" text-anchor="middle" font-size="8" fill="#a16207">H ∈ ℝ³ˣ³ (RANSAC pitch keypoints)</text>
      </g>

      <!-- Geometric Perspective Warp Diagram -->
      <g transform="translate(10, 60)">
        <!-- Image trapezoid (camera) -->
        <polygon points="8,24 26,6 68,6 86,24" fill="#fee2e2" stroke="#ef4444" stroke-width="1" stroke-dasharray="2 2" />
        <text x="47" y="17" text-anchor="middle" font-size="7.5" fill="#991b1b">Image (u,v)</text>

        <!-- Warp Curved Arrow -->
        <path d="M 94 15 C 106 15, 106 32, 96 35" fill="none" stroke="#ca8a04" stroke-width="1.2" marker-end="url(#arr-amber)" />
        <text x="108" y="26" class="mono" font-size="8.5" font-weight="700" fill="#b45309">H</text>

        <!-- Metric Rectangle (pitch) -->
        <rect x="120" y="8" width="58" height="28" fill="#dcfce7" stroke="#16a34a" stroke-width="1" />
        <text x="149" y="24" text-anchor="middle" font-size="7.5" font-weight="600" fill="#15803d">Metric (X,Y)</text>
      </g>

      <text x="10" y="106" class="mono" font-size="8" fill="#047857">P_i(t) = (X_i, Y_i) ∈ [0,105]×[0,68] [m]</text>
    </g>
  </g>

  <!-- Arrow to 2D Pitch -->
  <line x1="680" y1="205" x2="706" y2="205" stroke="#16a34a" stroke-width="1.5" marker-end="url(#arr-green)" />

  <!-- ========================================================================= -->
  <!-- 4. TOP-DOWN METRIC PITCH SPACE & TACTICAL SPATIAL PRIORS                  -->
  <!-- ========================================================================= -->
  <g transform="translate(712, 95)">
    <text x="50" y="0" class="stage-title">4. Metric 2D Pitch Space &amp; Spatial Priors</text>

    <!-- Pitch Field Visualization (High Quality Vector Pitch) -->
    <g transform="translate(0, 15)">
      <!-- Green Pitch Surface -->
      <rect width="360" height="225" rx="3" fill="#15803d" stroke="#166534" stroke-width="1.3" />

      <!-- White Pitch Markings -->
      <rect x="14" y="14" width="332" height="197" fill="none" stroke="#ffffff" stroke-width="1.2" opacity="0.9" />
      <line x1="180" y1="14" x2="180" y2="211" stroke="#ffffff" stroke-width="1.2" opacity="0.9" />
      <circle cx="180" cy="112" r="30" fill="none" stroke="#ffffff" stroke-width="1.2" opacity="0.9" />
      <circle cx="180" cy="112" r="1.8" fill="#ffffff" />
      <!-- Penalty Box Left -->
      <rect x="14" y="58" width="52" height="108" fill="none" stroke="#ffffff" stroke-width="1.2" opacity="0.9" />
      <rect x="14" y="82" width="16" height="60" fill="none" stroke="#ffffff" stroke-width="1" opacity="0.9" />
      <!-- Penalty Box Right -->
      <rect x="294" y="58" width="52" height="108" fill="none" stroke="#ffffff" stroke-width="1.2" opacity="0.9" />
      <rect x="330" y="82" width="16" height="60" fill="none" stroke="#ffffff" stroke-width="1" opacity="0.9" />

      <!-- FEATURE 1: DEFENSIVE CONVEX HULL (COMPACTNESS) -->
      <polygon points="72,68 115,60 140,96 130,150 88,165 62,125" fill="#ef4444" fill-opacity="0.25" stroke="#ef4444" stroke-width="1.5" stroke-dasharray="3 2" />
      <!-- Defenders on vertices -->
      <circle cx="72" cy="68" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />
      <circle cx="115" cy="60" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />
      <circle cx="140" cy="96" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />
      <circle cx="130" cy="150" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />
      <circle cx="88" cy="165" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />
      <circle cx="62" cy="125" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />
      <!-- Interior defenders -->
      <circle cx="92" cy="102" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />
      <circle cx="106" cy="130" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />

      <!-- Convex Hull Area Annotation -->
      <rect x="72" y="108" width="62" height="16" rx="2" fill="#000000" fill-opacity="0.7" />
      <text x="103" y="119" text-anchor="middle" font-size="8" font-weight="600" fill="#ffffff">A_hull = 684 m²</text>

      <!-- FEATURE 2: ATTACKING TRANSITION PACE VECTOR -->
      <circle cx="165" cy="138" r="3.8" fill="#3b82f6" stroke="#ffffff" stroke-width="1" />
      <circle cx="170" cy="134" r="2" fill="#facc15" stroke="#000" stroke-width="0.6" />
      <circle cx="258" cy="94" r="3.8" fill="#3b82f6" stroke="#ffffff" stroke-width="1" />
      <path d="M 172 134 C 202 124, 228 111, 252 98" fill="none" stroke="#facc15" stroke-width="2" stroke-dasharray="3 2" marker-end="url(#arr-amber)" />
      
      <rect x="184" y="96" width="62" height="16" rx="2" fill="#000000" fill-opacity="0.7" />
      <text x="215" y="107" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#fde047">v = 7.8 m/s</text>

      <!-- FEATURE 3: PENALTY BOX CONGESTION CONE -->
      <circle cx="268" cy="132" r="3.8" fill="#3b82f6" stroke="#ffffff" stroke-width="1" />
      <polygon points="268,132 344,92 344,132" fill="#f59e0b" fill-opacity="0.25" stroke="#f59e0b" stroke-width="0.8" stroke-dasharray="2 2" />
      <!-- Defenders in cone -->
      <circle cx="302" cy="122" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />
      <circle cx="318" cy="112" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />
      <circle cx="328" cy="125" r="3.2" fill="#ef4444" stroke="#ffffff" stroke-width="0.8" />

      <rect x="274" y="66" width="68" height="16" rx="2" fill="#000000" fill-opacity="0.7" />
      <text x="308" y="77" text-anchor="middle" font-size="8" font-weight="600" fill="#fef3c7">ρ_box = 3 defs</text>
    </g>

    <!-- Pitch Dimensions Footer -->
    <text x="180" y="254" text-anchor="middle" font-size="8.5" fill="#64748b">Metric Dimensions: Standard Premier League Pitch (105m × 68m)</text>
  </g>

  <!-- Arrow to Emitted Feature Tensor -->
  <line x1="1078" y1="205" x2="1104" y2="205" stroke="#475569" stroke-width="1.3" marker-end="url(#arr)" />

  <!-- ========================================================================= -->
  <!-- 5. EMITTED SPATIAL-TACTICAL TENSOR (OUTPUT TOKENS)                        -->
  <!-- ========================================================================= -->
  <g transform="translate(1110, 95)">
    <text x="0" y="0" class="stage-title">5. Spatial Vector</text>

    <!-- Array of Green Output Tokens (like Reference 2) -->
    <g transform="translate(0, 18)">
      <text x="0" y="0" class="mono" font-size="11" font-weight="600" fill="#15803d">x_vis ∈ ℝ⁶</text>

      <g transform="translate(0, 10)">
        <!-- Cell 1: Compactness -->
        <rect width="68" height="22" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1.2" />
        <text x="34" y="14" text-anchor="middle" class="mono" font-size="9" font-weight="600" fill="#15803d">A_hull</text>

        <!-- Cell 2: Transition Pace -->
        <rect y="26" width="68" height="22" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1.2" />
        <text x="34" y="40" text-anchor="middle" class="mono" font-size="9" font-weight="600" fill="#15803d">v_trans</text>

        <!-- Cell 3: Congestion -->
        <rect y="52" width="68" height="22" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1.2" />
        <text x="34" y="66" text-anchor="middle" class="mono" font-size="9" font-weight="600" fill="#15803d">ρ_box</text>

        <!-- Cell 4: High Speed Distance -->
        <rect y="78" width="68" height="22" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1.2" />
        <text x="34" y="92" text-anchor="middle" class="mono" font-size="9" font-weight="600" fill="#15803d">d_HSR</text>

        <!-- Cell 5: Width Spread -->
        <rect y="104" width="68" height="22" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1.2" />
        <text x="34" y="118" text-anchor="middle" class="mono" font-size="9" font-weight="600" fill="#15803d">σ_width</text>

        <!-- Cell 6: Depth Stretch -->
        <rect y="130" width="68" height="22" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1.2" />
        <text x="34" y="144" text-anchor="middle" class="mono" font-size="9" font-weight="600" fill="#15803d">τ_depth</text>
      </g>

      <text x="34" y="180" text-anchor="middle" font-size="8" fill="#64748b">Appended to</text>
      <text x="34" y="192" text-anchor="middle" font-size="8" font-weight="600" fill="#0f172a">Prediction Model</text>
    </g>
  </g>

  <!-- ========================================================================= -->
  <!-- BOTTOM PANEL: FORMAL MATHEMATICAL FORMULATIONS                            -->
  <!-- ========================================================================= -->
  <g transform="translate(35, 375)">
    <line x1="0" y1="0" x2="1250" y2="0" stroke="#e2e8f0" stroke-width="1.2" />
    <text x="0" y="24" class="stage-title">Mathematical Tactical Formulations &amp; Spatial Constraints</text>

    <!-- Formula 1: Defensive Block Compactness -->
    <g transform="translate(0, 36)">
      <rect width="380" height="160" rx="3" fill="#faf5ff" stroke="#d8b4fe" stroke-width="1" />
      <text x="14" y="22" font-size="11" font-weight="700" fill="#6b21a8">1. Defensive Block Compactness (Convex Hull)</text>
      
      <text x="14" y="48" class="mono" font-size="10" font-weight="600" fill="#581c87">
        A_hull(P_def) = 0.5 · | ∑ (X_i Y_{i+1} − X_{i+1} Y_i) |
      </text>
      
      <text x="14" y="74" font-size="9.5" fill="#4a044e">• Quantifies tactical spatial compression of 10 outfield defenders.</text>
      <text x="14" y="90" font-size="9.5" fill="#4a044e">• Low area (350–550 m²) reflects low-block defensive organization.</text>
      <text x="14" y="106" font-size="9.5" fill="#4a044e">• High area (750+ m²) signals open channels, fatigue, or counter-risk.</text>
      <line x1="14" y1="120" x2="366" y2="120" stroke="#e9d5ff" stroke-width="0.8" />
      <text x="14" y="136" font-size="8.5" font-weight="600" fill="#6b21a8">Metric: Square meters (m²) | Sampling: 5 Hz temporal window</text>
    </g>

    <!-- Formula 2: Attacking Transition Pace -->
    <g transform="translate(415, 36)">
      <rect width="380" height="160" rx="3" fill="#fff7ed" stroke="#fed7aa" stroke-width="1" />
      <text x="14" y="22" font-size="11" font-weight="700" fill="#c2410c">2. Transition Pace Differential (Counter Speed)</text>
      
      <text x="14" y="48" class="mono" font-size="10" font-weight="600" fill="#9a3412">
        v_trans = ΔX_pitch / Δt,  where ΔX crosses pitch thirds
      </text>
      
      <text x="14" y="74" font-size="9.5" fill="#7c2d12">• Measures ball progression speed during transition from defensive to attacking third.</text>
      <text x="14" y="90" font-size="9.5" fill="#7c2d12">• Separates slow positional build-up (2–4 m/s) from rapid counters (7–11 m/s).</text>
      <text x="14" y="106" font-size="9.5" fill="#7c2d12">• Directly correlates with high-quality big chances (high xG per shot).</text>
      <line x1="14" y1="120" x2="366" y2="120" stroke="#fed7aa" stroke-width="0.8" />
      <text x="14" y="136" font-size="8.5" font-weight="600" fill="#c2410c">Metric: Meters per second (m/s) | Threshold: > 6.5 m/s (Fast Break)</text>
    </g>

    <!-- Formula 3: Penalty Box Congestion -->
    <g transform="translate(830, 36)">
      <rect width="420" height="160" rx="3" fill="#f0fdf4" stroke="#bbf7d0" stroke-width="1" />
      <text x="14" y="22" font-size="11" font-weight="700" fill="#15803d">3. Penalty Box Congestion &amp; Shot Suppression</text>
      
      <text x="14" y="48" class="mono" font-size="10" font-weight="600" fill="#14532d">
        ρ_box = ∑ 𝟙( ||P_j − P_goal|| ≤ R  ∧  θ_j ∈ [−θ_c, +θ_c] )
      </text>
      
      <text x="14" y="74" font-size="9.5" fill="#064e3b">• Counts opponent bodies occupying the direct triangle to goal.</text>
      <text x="14" y="90" font-size="9.5" fill="#064e3b">• Explains why teams with high raw possession fail to score (shot blocking).</text>
      <text x="14" y="106" font-size="9.5" fill="#064e3b">• Critical prior for resolving 0-0 and 1-1 low-scoring stalemates.</text>
      <line x1="14" y1="120" x2="406" y2="120" stroke="#bbf7d0" stroke-width="0.8" />
      <text x="14" y="136" font-size="8.5" font-weight="600" fill="#15803d">Metric: Defender count | Cone: 45° apex from ball to goal posts</text>
    </g>
  </g>

</svg>'''
    return svg

def generate_paper_fig2() -> str:
    """
    Fig 2: Multi-Modal Multi-Task Match Prediction Architecture (MatchOrdinalNet).
    Modeled directly on Reference 1:
      - Token arrays (x_tab, x_vis)
      - Linear projection bars
      - House-shaped context query (q_ctx)
      - Circle plus addition node (⊕)
      - Transformer bottleneck block with Self-Attention (Q, K, V) and Feed-Forward LayerNorm/GELU
      - Bifurcation to Dual Output Task Heads (1X2 Probabilities & 7-Class Ordinal Margin)
    """
    svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1320 620" width="100%" height="100%">
  <defs>
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Crimson+Pro:ital,wght@0,400;0,600;0,700;1,400;1,600&amp;family=Inter:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;500;600&amp;display=swap');
      text { font-family: 'Inter', system-ui, -apple-system, sans-serif; }
      .serif { font-family: 'Crimson Pro', 'Times New Roman', serif; }
      .mono { font-family: 'JetBrains Mono', monospace; }
      .title { font-size: 16px; font-weight: 700; fill: #0f172a; }
      .subtitle { font-family: 'Crimson Pro', serif; font-size: 13px; font-weight: 400; fill: #475569; font-style: italic; }
      .stage-title { font-size: 11px; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; fill: #475569; }
      .block-title { font-size: 11.5px; font-weight: 600; fill: #0f172a; }
    </style>

    <marker id="marr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#475569" />
    </marker>
    <marker id="marr-blue" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0284c7" />
    </marker>
    <marker id="marr-green" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#16a34a" />
    </marker>
    <marker id="marr-amber" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#d97706" />
    </marker>
    <marker id="marr-teal" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0d9488" />
    </marker>
  </defs>

  <!-- Clean Academic White Background -->
  <rect width="1320" height="620" fill="#ffffff" />
  
  <!-- Outer Frame -->
  <rect x="14" y="14" width="1292" height="592" rx="4" fill="#ffffff" stroke="#cbd5e1" stroke-width="1.2" />

  <!-- Top Title Header -->
  <text x="35" y="42" class="title">Figure 2: Multi-Modal Multi-Task Match Prediction Architecture (MatchOrdinalNet)</text>
  <text x="35" y="60" class="subtitle">Unified cross-modal fusion linking longitudinal tabular records with spatial-tactical vision priors into calibrated 1X2 probabilities and ordinal margins.</text>
  <line x1="35" y1="72" x2="1285" y2="72" stroke="#e2e8f0" stroke-width="1.2" />

  <!-- ========================================================================= -->
  <!-- 1. MULTI-MODAL INPUT STREAMS & TOKEN ARRAYS                               -->
  <!-- ========================================================================= -->
  <g transform="translate(35, 95)">
    <text x="0" y="0" class="stage-title">1. Multi-Modal Token Streams</text>

    <!-- STREAM 1: TABULAR EVENT & LONGITUDINAL FEATURES (Top) -->
    <g transform="translate(0, 18)">
      <text x="0" y="0" class="block-title" fill="#0369a1">Modality I: Tabular Signals</text>
      <text x="0" y="13" font-size="8.5" fill="#64748b">Elo ratings, form decay, rest days, squad Z-scores</text>

      <!-- Token Grid (3 rows x 4 cols, like Reference 2 Input Array) -->
      <g transform="translate(0, 22)">
        <!-- Row 1 -->
        <rect width="38" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="19" y="13" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">Elo_H</text>

        <rect x="42" width="38" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="61" y="13" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">Elo_A</text>

        <rect x="84" width="38" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="103" y="13" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">ΔElo</text>

        <rect x="126" width="38" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="145" y="13" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">xG_5</text>

        <!-- Row 2 -->
        <rect y="24" width="38" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="19" y="37" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">Pts_5</text>

        <rect x="42" y="24" width="38" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="61" y="37" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">Rest</text>

        <rect x="84" y="24" width="38" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="103" y="37" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">Fat_14</text>

        <rect x="126" y="24" width="38" height="20" rx="2" fill="#f1f5f9" stroke="#cbd5e1" stroke-width="0.8" />
        <text x="145" y="37" text-anchor="middle" class="mono" font-size="8" fill="#64748b">...</text>

        <!-- Row 3 -->
        <rect y="48" width="52" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="26" y="61" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">Z_att</text>

        <rect x="56" y="48" width="52" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="82" y="61" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">Z_def</text>

        <rect x="112" y="48" width="52" height="20" rx="2" fill="#e0f2fe" stroke="#0284c7" stroke-width="1" />
        <text x="138" y="61" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#0369a1">Z_rot</text>
      </g>

      <!-- Tensor label -->
      <text x="82" y="104" text-anchor="middle" class="mono" font-size="9.5" font-weight="600" fill="#0284c7">x_tab ∈ ℝ⁶¹</text>

      <!-- Slim Linear Projection Bar W_tab -->
      <g transform="translate(178, 22)">
        <rect width="16" height="68" rx="2" fill="#bae6fd" stroke="#0284c7" stroke-width="1.2" />
        <text x="8" y="38" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#0369a1" transform="rotate(-90 8 38)">W_tab</text>
      </g>
    </g>

    <!-- STREAM 2: SPATIAL COMPUTER VISION FEATURES (Bottom) -->
    <g transform="translate(0, 150)">
      <text x="0" y="0" class="block-title" fill="#15803d">Modality II: Spatial Tracking</text>
      <text x="0" y="13" font-size="8.5" fill="#64748b">Pitch homography metrics &amp; compactness</text>

      <!-- Vision Token Cells (2 rows x 3 cols) -->
      <g transform="translate(0, 22)">
        <rect width="52" height="20" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1" />
        <text x="26" y="13" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#15803d">A_hull</text>

        <rect x="56" width="52" height="20" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1" />
        <text x="82" y="13" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#15803d">v_trans</text>

        <rect x="112" width="52" height="20" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1" />
        <text x="138" y="13" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#15803d">ρ_box</text>

        <rect y="24" width="52" height="20" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1" />
        <text x="26" y="37" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#15803d">d_HSR</text>

        <rect x="56" y="24" width="52" height="20" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1" />
        <text x="82" y="37" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#15803d">σ_width</text>

        <rect x="112" y="24" width="52" height="20" rx="2" fill="#dcfce7" stroke="#16a34a" stroke-width="1" />
        <text x="138" y="37" text-anchor="middle" class="mono" font-size="8" font-weight="600" fill="#15803d">τ_depth</text>
      </g>

      <!-- Tensor label -->
      <text x="82" y="80" text-anchor="middle" class="mono" font-size="9.5" font-weight="600" fill="#16a34a">x_vis ∈ ℝ⁶</text>

      <!-- Slim Linear Projection Bar W_vis -->
      <g transform="translate(178, 22)">
        <rect width="16" height="44" rx="2" fill="#bbf7d0" stroke="#16a34a" stroke-width="1.2" />
        <text x="8" y="26" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#166534" transform="rotate(-90 8 26)">W_vis</text>
      </g>
    </g>
  </g>

  <!-- Connectors from Projection Bars to Circle Plus Operator -->
  <path d="M 230 152 C 255 152, 255 188, 275 188" fill="none" stroke="#0284c7" stroke-width="1.4" marker-end="url(#marr-blue)" />
  <path d="M 230 215 C 255 215, 255 188, 275 188" fill="none" stroke="#16a34a" stroke-width="1.4" marker-end="url(#marr-green)" />

  <!-- ========================================================================= -->
  <!-- 2. CROSS-MODAL FUSION & CONTEXT QUERY (⊕ NODE)                            -->
  <!-- ========================================================================= -->
  <g transform="translate(282, 168)">
    <!-- Circle with Plus Operator ⊕ -->
    <circle cx="20" cy="20" r="14" fill="#ffffff" stroke="#334155" stroke-width="1.5" />
    <line x1="12" y1="20" x2="28" y2="20" stroke="#334155" stroke-width="2" />
    <line x1="20" y1="12" x2="20" y2="28" stroke="#334155" stroke-width="2" />

    <!-- House-Shaped Context Query Token (q_ctx) Feeding from Above -->
    <g transform="translate(6, -56)">
      <polygon points="0,0 28,0 28,20 14,28 0,20" fill="#f3e8ff" stroke="#9333ea" stroke-width="1.2" />
      <text x="14" y="13" text-anchor="middle" class="mono" font-size="8.5" font-weight="700" fill="#6b21a8">q_ctx</text>
      <line x1="14" y1="29" x2="14" y2="48" stroke="#9333ea" stroke-width="1.2" marker-end="url(#marr)" />
      
      <text x="14" y="-5" text-anchor="middle" font-size="8" font-weight="600" fill="#6b21a8">Context Query</text>
      <text x="14" y="-15" text-anchor="middle" font-size="7.5" fill="#7e22ce">(HFA + Rest)</text>
    </g>

    <!-- Fused Embedding Label -->
    <text x="20" y="48" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#334155">e_fuse ∈ ℝ⁶⁴</text>
  </g>

  <!-- Arrow from Fusion to Transformer Bottleneck -->
  <line x1="322" y1="188" x2="352" y2="188" stroke="#475569" stroke-width="1.4" marker-end="url(#marr)" />

  <!-- ========================================================================= -->
  <!-- 3. DENSE BOTTLENECK TRANSFORMER BLOCK                                      -->
  <!-- ========================================================================= -->
  <g transform="translate(358, 95)">
    <text x="25" y="0" class="stage-title">2. Transformer Bottleneck Backbone (×2)</text>

    <!-- Dashed Bounding Box -->
    <rect x="0" y="15" width="280" height="245" rx="5" fill="#f8fafc" stroke="#64748b" stroke-width="1.2" stroke-dasharray="4 3" />
    <text x="268" y="30" text-anchor="end" font-size="8.5" font-weight="600" fill="#64748b">Shared Backbone</text>

    <!-- Self-Attention Sub-Block -->
    <g transform="translate(14, 34)">
      <rect width="252" height="92" rx="3" fill="#dcfce7" stroke="#86efac" stroke-width="1.2" />
      <text x="126" y="18" text-anchor="middle" class="block-title" fill="#15803d">Multi-Head Self-Attention</text>

      <!-- Explicit Q, K, V Token Columns -->
      <g transform="translate(18, 28)">
        <!-- Q -->
        <rect width="18" height="26" rx="2" fill="#ffffff" stroke="#16a34a" stroke-width="1.2" />
        <text x="9" y="17" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="#15803d">Q</text>
        <!-- K -->
        <rect x="24" width="18" height="26" rx="2" fill="#ffffff" stroke="#16a34a" stroke-width="1.2" />
        <text x="33" y="17" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="#15803d">K</text>
        <!-- V -->
        <rect x="48" width="18" height="26" rx="2" fill="#ffffff" stroke="#16a34a" stroke-width="1.2" />
        <text x="57" y="17" text-anchor="middle" class="mono" font-size="10" font-weight="700" fill="#15803d">V</text>

        <!-- Attention Formula -->
        <text x="78" y="14" class="mono" font-size="8.5" font-weight="600" fill="#166534">Attention(Q, K, V)</text>
        <text x="78" y="26" class="mono" font-size="8" fill="#166534">= Softmax(Q Kᵀ / √d_k) · V</text>
        <text x="78" y="38" font-size="7.5" fill="#15803d">4 heads, key dimension d_k = 16</text>
      </g>

      <!-- Output Bar -->
      <rect x="18" y="68" width="216" height="16" rx="2" fill="#ffffff" stroke="#86efac" />
      <text x="126" y="80" text-anchor="middle" class="mono" font-size="8.5" fill="#166534">h_attn ∈ ℝ⁶⁴</text>
    </g>

    <!-- Vertical Arrow Between Sub-Blocks -->
    <line x1="140" y1="130" x2="140" y2="142" stroke="#475569" stroke-width="1.2" marker-end="url(#marr)" />

    <!-- Feed-Forward Bottleneck & Regularization Sub-Block -->
    <g transform="translate(14, 146)">
      <rect width="252" height="100" rx="3" fill="#eff6ff" stroke="#93c5fd" stroke-width="1.2" />
      <text x="126" y="16" text-anchor="middle" class="block-title" font-size="10.5" fill="#1e40af">Feed-Forward Bottleneck &amp; Regularization</text>

      <!-- Sub-layers -->
      <g transform="translate(10, 24)">
        <rect width="110" height="20" rx="2" fill="#ffffff" stroke="#60a5fa" />
        <text x="55" y="13" text-anchor="middle" class="mono" font-size="8" fill="#1e40af">Dense(64 → 32)</text>

        <rect x="118" width="110" height="20" rx="2" fill="#ffffff" stroke="#60a5fa" />
        <text x="173" y="13" text-anchor="middle" class="mono" font-size="8" fill="#1e40af">LayerNorm(32)</text>

        <rect y="24" width="110" height="20" rx="2" fill="#ffffff" stroke="#60a5fa" />
        <text x="55" y="37" text-anchor="middle" class="mono" font-size="8" fill="#1e40af">GELU Activation</text>

        <rect x="118" y="24" width="110" height="20" rx="2" fill="#ffffff" stroke="#60a5fa" />
        <text x="173" y="37" text-anchor="middle" class="mono" font-size="8" fill="#1e40af">Dropout(p=0.25)</text>
      </g>

      <!-- Latent Bottleneck Token -->
      <rect x="10" y="74" width="228" height="16" rx="2" fill="#1e40af" />
      <text x="124" y="86" text-anchor="middle" class="mono" font-size="8.5" font-weight="600" fill="#ffffff">Latent Bottleneck: z ∈ ℝ³²</text>
    </g>
  </g>

  <!-- Output Latent Token House (like Reference 1) -->
  <g transform="translate(650, 195)">
    <polygon points="0,0 18,0 26,13 18,26 0,26" fill="#ffedd5" stroke="#ea580c" stroke-width="1.3" />
    <text x="10" y="17" text-anchor="middle" class="mono" font-size="9" font-weight="700" fill="#c2410c">z</text>
  </g>

  <!-- Bifurcation Arrows to Dual Output Task Heads -->
  <path d="M 680 208 C 705 208, 705 140, 730 140" fill="none" stroke="#d97706" stroke-width="1.5" marker-end="url(#marr-amber)" />
  <path d="M 680 208 C 705 208, 705 260, 730 260" fill="none" stroke="#0d9488" stroke-width="1.5" marker-end="url(#marr-teal)" />

  <!-- ========================================================================= -->
  <!-- 4. DUAL OUTPUT TASK HEADS & LOSS FORMULATION                               -->
  <!-- ========================================================================= -->
  <g transform="translate(738, 95)">
    <text x="25" y="0" class="stage-title">3. Multi-Task Output Heads &amp; Probability Calibration</text>

    <!-- HEAD 1: CALIBRATED 1X2 MATCH OUTCOME PROBABILITIES (Top) -->
    <g transform="translate(0, 15)">
      <rect width="530" height="115" rx="3" fill="#fffbeb" stroke="#fcd34d" stroke-width="1.2" />
      
      <!-- Head Title -->
      <text x="14" y="18" class="block-title" fill="#92400e">Head 1: 1X2 Discrete Outcome Probabilities</text>
      <text x="280" y="18" class="mono" font-size="8.5" font-weight="600" fill="#b45309">Linear(32 → 3) + Softmax(T*)</text>

      <!-- Horizontal Probability Bars -->
      <g transform="translate(14, 28)">
        <!-- Home Win -->
        <text x="0" y="13" class="mono" font-size="9" fill="#334155">Home (1): 48.3%</text>
        <rect x="90" y="4" width="150" height="11" rx="2" fill="#e2e8f0" />
        <rect x="90" y="4" width="72" height="11" rx="2" fill="#3b82f6" />
        <text x="248" y="13" font-size="8" fill="#64748b">Fair: 2.07</text>

        <!-- Draw (Highlighted) -->
        <text x="0" y="32" class="mono" font-size="9" font-weight="700" fill="#b45309">Draw (X): 26.5%</text>
        <rect x="90" y="23" width="150" height="11" rx="2" fill="#e2e8f0" />
        <rect x="90" y="23" width="40" height="11" rx="2" fill="#f59e0b" />
        <text x="248" y="32" class="mono" font-size="8" font-weight="700" fill="#b45309">α=1.70 Boost</text>

        <!-- Away Win -->
        <text x="0" y="51" class="mono" font-size="9" fill="#334155">Away (2): 25.2%</text>
        <rect x="90" y="42" width="150" height="11" rx="2" fill="#e2e8f0" />
        <rect x="90" y="42" width="38" height="11" rx="2" fill="#ef4444" />
        <text x="248" y="51" font-size="8" fill="#64748b">Fair: 3.97</text>
      </g>

      <!-- Calibration Summary Badge (Dedicated Space on Right) -->
      <g transform="translate(390, 24)">
        <rect width="125" height="52" rx="2" fill="#ffffff" stroke="#fef08a" />
        <text x="62" y="14" text-anchor="middle" font-size="8" font-weight="600" fill="#713f12">ECE Calibration</text>
        <text x="62" y="28" text-anchor="middle" class="mono" font-size="8.5" font-weight="700" fill="#047857">0.082 → 0.034</text>
        <text x="62" y="42" text-anchor="middle" font-size="7.5" fill="#b45309">T* = 1.053 (Scaled)</text>
      </g>

      <!-- Loss Formula -->
      <text x="14" y="100" class="mono" font-size="8.5" fill="#92400e">
        ℒ_1X2 = − ∑ y_k log(p̂_k)   [Label Smoothing ε = 0.05]
      </text>
    </g>

    <!-- HEAD 2: 7-CLASS ORDINAL VICTORY MARGIN (Bottom) -->
    <g transform="translate(0, 138)">
      <rect width="530" height="122" rx="3" fill="#f0fdfa" stroke="#5eead4" stroke-width="1.2" />
      
      <!-- Head Title -->
      <text x="14" y="18" class="block-title" fill="#0f766e">Head 2: 7-Class Ordinal Victory Margin Distribution</text>
      <text x="340" y="18" class="mono" font-size="8.5" font-weight="600" fill="#0d9488">Linear(32 → 7) + Softmax</text>

      <!-- Discrete Histogram Bars -->
      <g transform="translate(14, 28)">
        <!-- Bucket -3 -->
        <rect x="0" y="20" width="24" height="16" rx="1" fill="#99f6e4" stroke="#0d9488" stroke-width="0.8" />
        <text x="12" y="46" text-anchor="middle" class="mono" font-size="8" fill="#134e4a">≤ -3</text>

        <!-- Bucket -2 -->
        <rect x="28" y="14" width="24" height="22" rx="1" fill="#99f6e4" stroke="#0d9488" stroke-width="0.8" />
        <text x="40" y="46" text-anchor="middle" class="mono" font-size="8" fill="#134e4a">-2</text>

        <!-- Bucket -1 -->
        <rect x="56" y="8" width="24" height="28" rx="1" fill="#99f6e4" stroke="#0d9488" stroke-width="0.8" />
        <text x="68" y="46" text-anchor="middle" class="mono" font-size="8" fill="#134e4a">-1</text>

        <!-- Bucket 0 (DRAW - HIGHLIGHTED) -->
        <rect x="84" y="2" width="28" height="34" rx="1" fill="#fde047" stroke="#ca8a04" stroke-width="1.3" />
        <text x="98" y="46" text-anchor="middle" class="mono" font-size="8.5" font-weight="700" fill="#854d0e">0</text>

        <!-- Bucket +1 -->
        <rect x="116" y="4" width="24" height="32" rx="1" fill="#99f6e4" stroke="#0d9488" stroke-width="0.8" />
        <text x="128" y="46" text-anchor="middle" class="mono" font-size="8" fill="#134e4a">+1</text>

        <!-- Bucket +2 -->
        <rect x="144" y="12" width="24" height="24" rx="1" fill="#99f6e4" stroke="#0d9488" stroke-width="0.8" />
        <text x="156" y="46" text-anchor="middle" class="mono" font-size="8" fill="#134e4a">+2</text>

        <!-- Bucket +3 -->
        <rect x="172" y="20" width="24" height="16" rx="1" fill="#99f6e4" stroke="#0d9488" stroke-width="0.8" />
        <text x="184" y="46" text-anchor="middle" class="mono" font-size="8" fill="#134e4a">≥ +3</text>
      </g>

      <!-- Multi-Task Joint Loss Box -->
      <g transform="translate(235, 26)">
        <rect width="280" height="48" rx="2" fill="#ffffff" stroke="#99f6e4" />
        <text x="10" y="15" font-size="8" font-weight="600" fill="#0f766e">Joint Multi-Task Loss:</text>
        <text x="10" y="30" class="mono" font-size="9" font-weight="700" fill="#0f172a">ℒ_total = ℒ_1X2 + 0.35 · ℒ_margin</text>
        <text x="10" y="42" font-size="7.5" fill="#115e59">Margin 0 directly reinforces the Draw state.</text>
      </g>

      <!-- Loss formula -->
      <text x="14" y="106" class="mono" font-size="8.5" fill="#0f766e">
        ℒ_margin = − ∑ y_m log(p̂_m)   [Discrete ordinal goal margin regularization]
      </text>
    </g>
  </g>

  <!-- ========================================================================= -->
  <!-- BOTTOM PANEL: ARCHITECTURE CONTRACT & SPECIFICATIONS                      -->
  <!-- ========================================================================= -->
  <g transform="translate(35, 375)">
    <line x1="0" y1="0" x2="1250" y2="0" stroke="#e2e8f0" stroke-width="1.2" />
    <text x="0" y="24" class="stage-title">Network Architecture Specifications &amp; Regularization Contract</text>

    <!-- Card 1: Multi-Modal Dimension Contract -->
    <g transform="translate(0, 36)">
      <rect width="380" height="160" rx="3" fill="#f0f9ff" stroke="#bae6fd" stroke-width="1" />
      <text x="14" y="22" font-size="11" font-weight="700" fill="#0369a1">A. Multi-Modal Representation Contract</text>
      
      <text x="14" y="46" class="mono" font-size="9.5" font-weight="600" fill="#0369a1">Dim: x = [W_tab x_tab ‖ W_vis x_vis] ∈ ℝ⁶⁴</text>
      <text x="14" y="68" font-size="9.5" fill="#0c4a6e">• Tabular: 61 canonical features (Elo with MOV, form decay, rest, role Z-scores).</text>
      <text x="14" y="84" font-size="9.5" fill="#0c4a6e">• Vision: 6 tactical spatial features (Convex hull area, transition pace, congestion).</text>
      <text x="14" y="100" font-size="9.5" fill="#0c4a6e">• Preprocessing: StandardScaler fitted strictly on expanding walk-forward folds.</text>
      <text x="14" y="116" font-size="9.5" fill="#0c4a6e">• Zero future lookahead guarantee across all 2,320 Premier League matches.</text>
      <line x1="14" y1="126" x2="366" y2="126" stroke="#bae6fd" stroke-width="0.8" />
      <text x="14" y="142" font-size="8.5" font-weight="600" fill="#0284c7">Temporal Hygiene: Expanding walk-forward cross-validation folds (k=5)</text>
    </g>

    <!-- Card 2: Bottleneck & Small-N Defense -->
    <g transform="translate(415, 36)">
      <rect width="380" height="160" rx="3" fill="#faf5ff" stroke="#d8b4fe" stroke-width="1" />
      <text x="14" y="22" font-size="11" font-weight="700" fill="#6b21a8">B. Overfitting Defense in Small-N Regime</text>
      
      <text x="14" y="46" class="mono" font-size="9.5" font-weight="600" fill="#581c87">Capacity: [64 → 32] Bottleneck ≪ High-Capacity Nets</text>
      <text x="14" y="68" font-size="9.5" fill="#4a044e">• Football matches are high-noise, small-sample regime (~380 games/season).</text>
      <text x="14" y="84" font-size="9.5" fill="#4a044e">• Deep networks overfit instantly to ephemeral team form noise.</text>
      <text x="14" y="100" font-size="9.5" fill="#4a044e">• Constrained bottleneck (32 latents) enforces generalizable game invariants.</text>
      <text x="14" y="116" font-size="9.5" fill="#4a044e">• LayerNorm stabilizes multi-modal scale imbalances between tabular &amp; vision.</text>
      <line x1="14" y1="126" x2="366" y2="126" stroke="#d8b4fe" stroke-width="0.8" />
      <text x="14" y="142" font-size="8.5" font-weight="600" fill="#6b21a8">Regularization: Dropout(p=0.25) + Weight Decay (L2 = 1e-4) + GELU</text>
    </g>

    <!-- Card 3: Ordinal Multi-Task Coupling -->
    <g transform="translate(830, 36)">
      <rect width="420" height="160" rx="3" fill="#f0fdf4" stroke="#bbf7d0" stroke-width="1" />
      <text x="14" y="22" font-size="11" font-weight="700" fill="#15803d">C. Ordinal Margin Multi-Task Formulation</text>
      
      <text x="14" y="46" class="mono" font-size="9.5" font-weight="600" fill="#14532d">ℒ_total = ℒ_1X2 + 0.35 · ℒ_margin</text>
      <text x="14" y="68" font-size="9.5" fill="#064e3b">• Traditional multi-class loss treats a 1-0 win and a 5-0 thrashing identically.</text>
      <text x="14" y="84" font-size="9.5" fill="#064e3b">• Ordinal margins enforce distance awareness without unbounded MSE gradients.</text>
      <text x="14" y="100" font-size="9.5" fill="#064e3b">• Margin 0 aligns with Draw outcome, mitigating severe draw under-prediction.</text>
      <text x="14" y="116" font-size="9.5" fill="#064e3b">• Post-hoc temperature scaling (T* = 1.053) minimizes calibration drift (ECE 0.034).</text>
      <line x1="14" y1="126" x2="406" y2="126" stroke="#bbf7d0" stroke-width="0.8" />
      <text x="14" y="142" font-size="8.5" font-weight="600" fill="#15803d">Decision Rule: α = 1.70 on Draw probability lifts Macro F1 to 37.78%</text>
    </g>
  </g>

</svg>'''
    return svg

def main():
    p1 = DIAGRAMS_DIR / "paper_fig1_vision_pipeline.svg"
    p2 = DIAGRAMS_DIR / "paper_fig2_model_architecture.svg"
    
    with open(p1, "w", encoding="utf-8") as f:
        f.write(generate_paper_fig1())
    print(f"Generated {p1}")

    with open(p2, "w", encoding="utf-8") as f:
        f.write(generate_paper_fig2())
    print(f"Generated {p2}")

if __name__ == "__main__":
    main()
