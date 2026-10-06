"""
generate_academic_diagrams.py
Polished to perfection: zero hyphenations, flawless orthogonal routing,
spacious breathing room, and exact baseline alignment.
"""

import os
import subprocess
import fitz  # PyMuPDF

TIKZ_DIR = r"c:\Users\hp\Documents\Projects\football_pred\docs\diagrams\tikz"
SVG_DIR = r"c:\Users\hp\Documents\Projects\football_pred\docs\diagrams"
os.makedirs(TIKZ_DIR, exist_ok=True)
os.makedirs(SVG_DIR, exist_ok=True)

# ==============================================================================
# 1. POLISHED TIKZ DIAGRAMS
# ==============================================================================

TIKZ_VISION = r"""\documentclass[tikz,border=15pt]{standalone}
\usepackage{tikz}
\usetikzlibrary{shapes.geometric, arrows.meta, positioning, calc, fit, backgrounds}
\usepackage{amsmath, amssymb}

\definecolor{skyFill}{HTML}{E0F2FE}
\definecolor{skyStroke}{HTML}{0284C7}
\definecolor{greenFill}{HTML}{DCFCE7}
\definecolor{greenStroke}{HTML}{16A34A}
\definecolor{amberFill}{HTML}{FEF3C7}
\definecolor{amberStroke}{HTML}{D97706}
\definecolor{peachFill}{HTML}{FFEDD5}
\definecolor{peachStroke}{HTML}{EA580C}
\definecolor{containerFill}{HTML}{F8FAFC}
\definecolor{containerStroke}{HTML}{94A3B8}
\definecolor{textDark}{HTML}{0F172A}
\definecolor{textMuted}{HTML}{475569}

\begin{document}
\begin{tikzpicture}[
    font=\sffamily,
    >=Stealth,
    baseBlock/.style={
        line width=1.2pt, rounded corners=6pt,
        text=textDark, align=center, inner sep=9pt, minimum height=2.2cm
    },
    skyBlock/.style={baseBlock, draw=skyStroke, fill=skyFill},
    greenBlock/.style={baseBlock, draw=greenStroke, fill=greenFill},
    amberBlock/.style={baseBlock, draw=amberStroke, fill=amberFill},
    peachBlock/.style={baseBlock, draw=peachStroke, fill=peachFill},
    inputNode/.style={
        draw=containerStroke, line width=1.2pt, fill=containerFill, rounded corners=6pt,
        text=textDark, align=center, inner sep=9pt, minimum height=2.2cm
    },
    outputNode/.style={
        draw=greenStroke, line width=1.3pt, fill=greenFill, rounded corners=6pt,
        text=textDark, align=center, inner sep=9pt, minimum height=2.2cm
    },
    subBadge/.style={
        draw=peachStroke, line width=0.9pt, fill=white, rounded corners=4pt,
        text=textDark, align=left, inner sep=6pt, font=\small\sffamily
    }
]

  % Stage 0: Input Video
  \node[inputNode, text width=2.6cm] (input) at (0,0) {
    \textbf{Broadcast Video}\\[4pt]
    {\footnotesize Single camera}\\[1pt]
    {\footnotesize 1080p @ 25/50 fps}
  };

  % Stage 1: Detection
  \node[skyBlock, text width=2.8cm, right=1.0cm of input] (det) {
    \textbf{1. Detection}\\[4pt]
    {\small YOLOv8 / YOLOv11}\\[2pt]
    {\footnotesize 22 Players, Ref \& Ball}
  };

  % Stage 2: Tracking
  \node[greenBlock, text width=2.8cm, right=1.0cm of det] (track) {
    \textbf{2. Tracking}\\[4pt]
    {\small ByteTrack}\\[2pt]
    {\footnotesize Kalman + ID Re-ID}
  };

  % Stage 3: Homography (Wider text width to prevent Pitch Homography from breaking)
  \node[amberBlock, text width=4.0cm, right=1.0cm of track] (homo) {
    \textbf{3. Pitch Homography}\\[3pt]
    {\small Planar Matrix $\mathbf{H}$}\\[4pt]
    {\footnotesize $\begin{bmatrix} X \\ Y \\ 1 \end{bmatrix} = \mathbf{H} \begin{bmatrix} u \\ v \\ 1 \end{bmatrix}$}\\[4pt]
    {\scriptsize Maps to $105\text{m} \times 68\text{m}$ pitch}
  };

  % Stage 4: Tactical Metrics Container (Vertically centered on the main line)
  \node[subBadge, text width=4.3cm, right=1.5cm of homo.east, yshift=1.35cm] (m1) {
    \textbf{Block Compactness}\\
    {\footnotesize Outfield convex hull area ($m^2$)}
  };
  \node[subBadge, text width=4.3cm, below=0.35cm of m1] (m2) {
    \textbf{Transition Pace}\\
    {\footnotesize Progression velocity (m/s)}
  };
  \node[subBadge, text width=4.3cm, below=0.35cm of m2] (m3) {
    \textbf{Penalty Box Congestion}\\
    {\footnotesize Density in shooting cone}
  };

  \begin{scope}[on background layer]
    \node[draw=peachStroke, line width=1.3pt, fill=peachFill, rounded corners=8pt,
          inner sep=10pt, fit=(m1)(m2)(m3), label={[peachStroke, font=\bfseries\small]above:4. Spatial Tactical Metrics}] (container) {};
  \end{scope}

  % Stage 5: Fused Feature Vector
  \node[outputNode, text width=2.7cm, right=1.2cm of container] (out) {
    \textbf{Spatial Feature}\\[2pt]
    \textbf{Vector $\mathbf{x}_{\text{spatial}}$}\\[4pt]
    {\footnotesize Appended into 61-d}\\[1pt]
    {\footnotesize Match Model Matrix}
  };

  % Straight, Clean Connections along horizontal axis
  \draw[->, line width=1.4pt, color=textDark] (input) -- (det);
  \draw[->, line width=1.4pt, color=textDark] (det) -- (track);
  \draw[->, line width=1.4pt, color=textDark] (track) -- (homo);
  
  % Clean horizontal entry and exit from container
  \draw[->, line width=1.4pt, color=textDark] (homo) -- (container.west |- homo);
  \draw[->, line width=1.4pt, color=textDark] (container.east |- homo) -- (out);

\end{tikzpicture}
\end{document}
"""

TIKZ_MODEL = r"""\documentclass[tikz,border=15pt]{standalone}
\usepackage{tikz}
\usetikzlibrary{shapes.geometric, arrows.meta, positioning, calc, fit, backgrounds}
\usepackage{amsmath, amssymb}

\definecolor{skyFill}{HTML}{E0F2FE}
\definecolor{skyStroke}{HTML}{0284C7}
\definecolor{greenFill}{HTML}{DCFCE7}
\definecolor{greenStroke}{HTML}{16A34A}
\definecolor{amberFill}{HTML}{FEF3C7}
\definecolor{amberStroke}{HTML}{D97706}
\definecolor{peachFill}{HTML}{FFEDD5}
\definecolor{peachStroke}{HTML}{EA580C}
\definecolor{purpleFill}{HTML}{EDE9FE}
\definecolor{purpleStroke}{HTML}{7C3AED}
\definecolor{containerFill}{HTML}{F8FAFC}
\definecolor{containerStroke}{HTML}{94A3B8}
\definecolor{textDark}{HTML}{0F172A}
\definecolor{textMuted}{HTML}{475569}

\begin{document}
\begin{tikzpicture}[
    font=\sffamily,
    >=Stealth,
    baseBlock/.style={
        line width=1.2pt, rounded corners=6pt,
        text=textDark, align=center, inner sep=9pt
    },
    skyBlock/.style={baseBlock, draw=skyStroke, fill=skyFill},
    greenBlock/.style={baseBlock, draw=greenStroke, fill=greenFill},
    peachBlock/.style={baseBlock, draw=peachStroke, fill=peachFill},
    purpleBlock/.style={baseBlock, draw=purpleStroke, fill=purpleFill},
    inputNode/.style={
        draw=containerStroke, line width=1.2pt, fill=containerFill, rounded corners=6pt,
        text=textDark, align=center, inner sep=9pt, minimum height=2.0cm
    },
    operatorNode/.style={
        draw=textDark, line width=1.3pt, fill=white, circle, inner sep=2.5pt, font=\large\bfseries
    }
]

  % Input Feature Vector
  \node[inputNode, text width=3.0cm] (input) at (0,0) {
    \textbf{Input Vector}\\[3pt]
    $\mathbf{x} \in \mathbb{R}^{61}$\\[3pt]
    {\footnotesize StandardScaled}\\[-1pt]
    {\footnotesize Elo $\cdot$ Form $\cdot$ Rest $\cdot$ XI}
  };

  % Shared Bottleneck
  \node[skyBlock, text width=6.2cm, right=1.2cm of input] (bottleneck) {
    \textbf{Shared Neural Bottleneck}\\[4pt]
    {\small $\text{Linear}(61 \to 64) \to \text{LayerNorm} \to \text{GELU} \to \text{Dropout}(0.25)$}\\[3pt]
    {\small $\text{Linear}(64 \to 32) \to \text{LayerNorm} \to \text{GELU} \to \text{Dropout}(0.25)$}\\[4pt]
    {\footnotesize \textit{Regularized representation prevents tabular noise overfitting}}
  };

  % Dual Heads (Bifurcation with wider boxes to prevent hyphenation)
  \node[greenBlock, text width=5.4cm, above right=0.5cm and 1.4cm of bottleneck.east] (head1) {
    \textbf{Head 1: Outcome Probabilities}\\[3pt]
    {\small $\text{Linear}(32 \to 3) \to \text{Logits } [z_H, z_D, z_A]$}\\[3pt]
    {\footnotesize \textbf{Loss: } Smooth Cross-Entropy ($\epsilon=0.05$)}
  };

  \node[peachBlock, text width=5.4cm, below right=0.5cm and 1.4cm of bottleneck.east] (head2) {
    \textbf{Head 2: Discrete Goal Margin}\\[3pt]
    {\small $\text{Linear}(32 \to 7) \to \text{Margin } \{-3 \dots +3\}$}\\[3pt]
    {\footnotesize \textbf{Loss: } Cross-Entropy ($\lambda=0.35$)}
  };

  % Addition Operator for Joint Loss (Spaced comfortably)
  \coordinate (midHead) at ($(head1.east)!0.5!(head2.east)$);
  \node[operatorNode] (plus) at ($(midHead) + (1.6cm, 0)$) {$\oplus$};

  % Joint Training Objective Block
  \node[purpleBlock, text width=4.6cm, right=1.0cm of plus] (joint) {
    \textbf{Joint Training Objective}\\[4pt]
    $\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{1X2}} + 0.35 \cdot \mathcal{L}_{\text{margin}}$\\[4pt]
    {\footnotesize Margin 0 reinforces draws to improve game-state calibration}
  };

  % Connections
  \draw[->, line width=1.4pt, color=textDark] (input) -- (bottleneck);
  
  % Manhattan Split from Bottleneck to Heads
  \draw[->, line width=1.4pt, color=textDark] (bottleneck.east) -- ++(0.7,0) |- (head1.west);
  \draw[->, line width=1.4pt, color=textDark] (bottleneck.east) -- ++(0.7,0) |- (head2.west);

  % Clean Manhattan routing into plus operator (exits east, turns to plus)
  \draw[->, line width=1.4pt, color=textDark] (head1.east) -- ++(0.7,0) |- (plus.north);
  \draw[->, line width=1.4pt, color=textDark] (head2.east) -- ++(0.7,0) |- (plus.south);

  % Plus to Joint Loss
  \draw[->, line width=1.4pt, color=textDark] (plus) -- (joint);

\end{tikzpicture}
\end{document}
"""

TIKZ_CALIBRATION = r"""\documentclass[tikz,border=15pt]{standalone}
\usepackage{tikz}
\usetikzlibrary{shapes.geometric, arrows.meta, positioning, calc, fit, backgrounds}
\usepackage{amsmath, amssymb}

\definecolor{skyFill}{HTML}{E0F2FE}
\definecolor{skyStroke}{HTML}{0284C7}
\definecolor{greenFill}{HTML}{DCFCE7}
\definecolor{greenStroke}{HTML}{16A34A}
\definecolor{amberFill}{HTML}{FEF3C7}
\definecolor{amberStroke}{HTML}{D97706}
\definecolor{peachFill}{HTML}{FFEDD5}
\definecolor{peachStroke}{HTML}{EA580C}
\definecolor{containerFill}{HTML}{F8FAFC}
\definecolor{containerStroke}{HTML}{94A3B8}
\definecolor{textDark}{HTML}{0F172A}
\definecolor{textMuted}{HTML}{475569}

\begin{document}
\begin{tikzpicture}[
    font=\sffamily,
    >=Stealth,
    baseBlock/.style={
        line width=1.2pt, rounded corners=6pt,
        text=textDark, align=center, inner sep=9pt
    },
    skyBlock/.style={baseBlock, draw=skyStroke, fill=skyFill},
    greenBlock/.style={baseBlock, draw=greenStroke, fill=greenFill},
    peachBlock/.style={baseBlock, draw=peachStroke, fill=peachFill},
    inputNode/.style={
        draw=containerStroke, line width=1.2pt, fill=containerFill, rounded corners=6pt,
        text=textDark, align=center, inner sep=9pt, minimum height=1.3cm
    }
]

  % Top: Raw Ensemble Logits
  \node[inputNode, text width=7.2cm] (raw) at (0,0) {
    \textbf{Raw Ensemble Logits $[z_H, z_D, z_A]$}\\[3pt]
    {\footnotesize CatBoost (Oblivious) $\cdot$ XGBoost $\cdot$ LightGBM $\cdot$ MatchOrdinalNet}
  };

  % Center: Temperature Scaling
  \node[skyBlock, text width=7.8cm, below=1.0cm of raw] (temp) {
    \textbf{Post-Hoc Temperature Scaling}\\[2pt]
    {\small Optimal Parameter: $T^* = 1.0533$}\\[4pt]
    $z_{\text{cal}} = z / 1.0533 \quad\longrightarrow\quad \mathbf{P} = \text{Softmax}(z_{\text{cal}})$\\[4pt]
    {\footnotesize Minimizes validation NLL and softens overconfidence}\\[2pt]
    {\footnotesize \textbf{Expected Calibration Error cut from 0.082 to 0.034}}
  };

  % Split into Two Parallel Tracks Below (Sufficient width to prevent any hyphenation)
  \node[greenBlock, text width=6.0cm, below left=1.3cm and 0.4cm of temp.south] (track1) {
    \textbf{Track 1: Calibrated Probabilities}\\[4pt]
    {\small Fair Outcome Probabilities:}\\[2pt]
    $[P(H), P(D), P(A)]$\\[4pt]
    {\footnotesize $\bullet$ $\mathbf{ECE = 0.0343}$ (Beats market closing odds $0.049$)}\\
    {\footnotesize $\bullet$ True probability calibration}\\
    {\footnotesize $\bullet$ Used for risk modeling and forecasting}
  };

  \node[peachBlock, text width=6.0cm, below right=1.3cm and 0.4cm of temp.south] (track2) {
    \textbf{Track 2: Decision Policy}\\[4pt]
    {\small Asymmetric Draw Multiplier: $\alpha = 1.70$}\\[3pt]
    $\hat{y} = \arg\max \begin{bmatrix} P_H \\ \alpha \cdot P_D \\ P_A \end{bmatrix}$\\[4pt]
    {\footnotesize $\bullet$ Corrects draw rarity under standard $\arg\max$}\\
    {\footnotesize $\bullet$ Draw recall raised from 0\% to 18\%}\\
    {\footnotesize $\bullet$ $\mathbf{Macro\ F1 = 37.78\%}$ (Beats market benchmark $36.5\%$)}
  };

  % Connections
  \draw[->, line width=1.4pt, color=textDark] (raw) -- (temp);
  
  % Manhattan Split from Temp to Dual Tracks
  \draw[->, line width=1.4pt, color=textDark] (temp.south) -- ++(0,-0.5) -| (track1.north);
  \draw[->, line width=1.4pt, color=textDark] (temp.south) -- ++(0,-0.5) -| (track2.north);

\end{tikzpicture}
\end{document}
"""

with open(os.path.join(TIKZ_DIR, "vision_pipeline.tex"), "w", encoding="utf-8") as f:
    f.write(TIKZ_VISION)

with open(os.path.join(TIKZ_DIR, "model_architecture.tex"), "w", encoding="utf-8") as f:
    f.write(TIKZ_MODEL)

with open(os.path.join(TIKZ_DIR, "calibration_pipeline.tex"), "w", encoding="utf-8") as f:
    f.write(TIKZ_CALIBRATION)

# Compile with pdflatex
for name in ["vision_pipeline", "model_architecture", "calibration_pipeline"]:
    tex_path = os.path.join(TIKZ_DIR, f"{name}.tex")
    cmd = [
        "pdflatex",
        "-interaction=nonstopmode",
        "-disable-installer",
        f"-output-directory={TIKZ_DIR}",
        tex_path
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0:
        pdf_path = os.path.join(TIKZ_DIR, f"{name}.pdf")
        doc = fitz.open(pdf_path)
        page = doc[0]
        pix = page.get_pixmap(dpi=300)
        png_path = os.path.join(SVG_DIR, f"{name}.png")
        pix.save(png_path)
        print(f"Compiled and saved: {png_path}")
    else:
        print(f"Error compiling {name}.tex:")
        print(res.stdout[-300:])

# ==============================================================================
# 2. STANDALONE SVG DIAGRAMS
# ==============================================================================

SVG_VISION = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 280" width="100%" height="100%">
  <defs>
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;display=swap');
      text { font-family: 'Inter', system-ui, -apple-system, sans-serif; }
      .title { font-size: 13px; font-weight: 700; fill: #0f172a; }
      .sub { font-size: 11px; font-weight: 500; fill: #334155; }
      .desc { font-size: 9.5px; font-weight: 400; fill: #64748b; }
      .math { font-family: "Cambria Math", "Times New Roman", serif; font-style: italic; font-size: 11.5px; fill: #0f172a; }
    </style>
    <marker id="arr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0f172a" />
    </marker>
  </defs>

  <!-- Input: Broadcast Video -->
  <g transform="translate(15, 60)">
    <rect width="145" height="110" rx="8" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2" />
    <text x="72.5" y="36" text-anchor="middle" class="title">Broadcast Video</text>
    <text x="72.5" y="56" text-anchor="middle" class="sub">Single camera feed</text>
    <text x="72.5" y="76" text-anchor="middle" class="desc">1080p @ 25/50 fps</text>
  </g>

  <!-- Arrow 0 -> 1 -->
  <line x1="160" y1="115" x2="195" y2="115" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Stage 1: Detection -->
  <g transform="translate(200, 60)">
    <rect width="170" height="110" rx="8" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.2" />
    <text x="85" y="34" text-anchor="middle" class="title">1. Detection</text>
    <text x="85" y="54" text-anchor="middle" class="sub">YOLOv8 / YOLOv11</text>
    <text x="85" y="74" text-anchor="middle" class="desc">Bounding boxes for 22</text>
    <text x="85" y="89" text-anchor="middle" class="desc">players, referee &amp; ball</text>
  </g>

  <!-- Arrow 1 -> 2 -->
  <line x1="370" y1="115" x2="405" y2="115" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Stage 2: Tracking -->
  <g transform="translate(410, 60)">
    <rect width="170" height="110" rx="8" fill="#dcfce7" stroke="#16a34a" stroke-width="1.2" />
    <text x="85" y="34" text-anchor="middle" class="title">2. Multi-Obj Track</text>
    <text x="85" y="54" text-anchor="middle" class="sub">ByteTrack</text>
    <text x="85" y="74" text-anchor="middle" class="desc">Kalman filter state &amp;</text>
    <text x="85" y="89" text-anchor="middle" class="desc">persistent player IDs</text>
  </g>

  <!-- Arrow 2 -> 3 -->
  <line x1="580" y1="115" x2="615" y2="115" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Stage 3: Homography -->
  <g transform="translate(620, 60)">
    <rect width="185" height="110" rx="8" fill="#fef3c7" stroke="#d97706" stroke-width="1.2" />
    <text x="92.5" y="32" text-anchor="middle" class="title">3. Pitch Homography</text>
    <text x="92.5" y="52" text-anchor="middle" class="sub">Planar Matrix H</text>
    <text x="92.5" y="72" text-anchor="middle" class="math">[X, Y, 1]ᵀ = H · [u, v, 1]ᵀ</text>
    <text x="92.5" y="91" text-anchor="middle" class="desc">Maps to 105m × 68m 2D pitch</text>
  </g>

  <!-- Arrow 3 -> 4 (Strict Horizontal) -->
  <line x1="805" y1="115" x2="840" y2="115" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Stage 4: Tactical Metrics Container (Vertically centered) -->
  <g transform="translate(845, 20)">
    <rect width="270" height="190" rx="10" fill="#fff7ed" stroke="#ea580c" stroke-width="1.3" />
    <text x="135" y="26" text-anchor="middle" font-size="12px" font-weight="700" fill="#ea580c">4. Spatial Tactical Metrics</text>
    
    <!-- Metric 1 -->
    <rect x="12" y="38" width="246" height="42" rx="5" fill="#ffffff" stroke="#fed7aa" stroke-width="1" />
    <text x="20" y="55" font-size="11px" font-weight="600" fill="#0f172a">Defensive Block Compactness</text>
    <text x="20" y="71" font-size="9.5px" fill="#64748b">Outfield convex hull area (m²)</text>
    
    <!-- Metric 2 -->
    <rect x="12" y="87" width="246" height="42" rx="5" fill="#ffffff" stroke="#fed7aa" stroke-width="1" />
    <text x="20" y="104" font-size="11px" font-weight="600" fill="#0f172a">Transition Progression Pace</text>
    <text x="20" y="120" font-size="9.5px" fill="#64748b">Progression speed (m/s) out of defensive 3rd</text>
    
    <!-- Metric 3 -->
    <rect x="12" y="136" width="246" height="42" rx="5" fill="#ffffff" stroke="#fed7aa" stroke-width="1" />
    <text x="20" y="153" font-size="11px" font-weight="600" fill="#0f172a">Penalty Box Congestion</text>
    <text x="20" y="169" font-size="9.5px" fill="#64748b">Defensive density in shooting cone</text>
  </g>

  <!-- Output Arrow Down from Container -->
  <path d="M 980 210 V 238" fill="none" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Output Banner -->
  <g transform="translate(740, 242)">
    <rect width="380" height="28" rx="5" fill="#dcfce7" stroke="#16a34a" stroke-width="1.1" />
    <text x="190" y="18" text-anchor="middle" font-size="10.5px" font-weight="600" fill="#166534">
      Fused Spatial Feature Vector appended into 61-d match model matrix
    </text>
  </g>
</svg>'''

SVG_MODEL = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 310" width="100%" height="100%">
  <defs>
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;display=swap');
      text { font-family: 'Inter', system-ui, -apple-system, sans-serif; }
      .title { font-size: 13px; font-weight: 700; fill: #0f172a; }
      .sub { font-size: 11px; font-weight: 500; fill: #334155; }
      .desc { font-size: 9.5px; font-weight: 400; fill: #64748b; }
      .math { font-family: "Cambria Math", "Times New Roman", serif; font-style: italic; font-size: 12px; fill: #0f172a; }
    </style>
    <marker id="arr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0f172a" />
    </marker>
  </defs>

  <!-- Input Vector -->
  <g transform="translate(15, 95)">
    <rect width="140" height="110" rx="8" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2" />
    <text x="70" y="32" text-anchor="middle" class="title">Input Vector</text>
    <text x="70" y="54" text-anchor="middle" class="math">x ∈ ℝ⁶¹</text>
    <text x="70" y="74" text-anchor="middle" class="desc">StandardScaled</text>
    <text x="70" y="89" text-anchor="middle" class="desc">Elo · Form · Rest · XI</text>
  </g>

  <!-- Arrow Input -> Bottleneck -->
  <line x1="155" y1="150" x2="190" y2="150" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Shared Bottleneck -->
  <g transform="translate(195, 80)">
    <rect width="280" height="140" rx="8" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.3" />
    <text x="140" y="28" text-anchor="middle" class="title">Shared Neural Bottleneck</text>
    <rect x="15" y="40" width="250" height="30" rx="4" fill="#ffffff" stroke="#bae6fd" stroke-width="1" />
    <text x="140" y="59" text-anchor="middle" font-size="10px" font-weight="600" fill="#0369a1">Linear(61 → 64) → LayerNorm → GELU → Drop(0.25)</text>
    
    <rect x="15" y="78" width="250" height="30" rx="4" fill="#ffffff" stroke="#bae6fd" stroke-width="1" />
    <text x="140" y="97" text-anchor="middle" font-size="10px" font-weight="600" fill="#0369a1">Linear(64 → 32) → LayerNorm → GELU → Drop(0.25)</text>
    
    <text x="140" y="125" text-anchor="middle" class="desc">Structural regularization prevents tabular overfitting</text>
  </g>

  <!-- Manhattan Split from Bottleneck to Heads -->
  <path d="M 475 150 H 510 V 75 H 540" fill="none" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />
  <path d="M 475 150 H 510 V 225 H 540" fill="none" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Head 1: Outcome Head -->
  <g transform="translate(545, 25)">
    <rect width="245" height="100" rx="8" fill="#dcfce7" stroke="#16a34a" stroke-width="1.3" />
    <text x="122.5" y="26" text-anchor="middle" class="title">Head 1: Outcome Probabilities</text>
    <text x="122.5" y="48" text-anchor="middle" class="sub">Linear(32 → 3) → Logits [z_H, z_D, z_A]</text>
    <rect x="15" y="60" width="215" height="26" rx="4" fill="#ffffff" stroke="#bbf7d0" stroke-width="1" />
    <text x="122.5" y="77" text-anchor="middle" font-size="10px" font-weight="600" fill="#15803d">Loss: Smooth Cross-Entropy (ε = 0.05)</text>
  </g>

  <!-- Head 2: Margin Head -->
  <g transform="translate(545, 175)">
    <rect width="245" height="100" rx="8" fill="#ffedd5" stroke="#ea580c" stroke-width="1.3" />
    <text x="122.5" y="26" text-anchor="middle" class="title">Head 2: Discrete Goal Margin</text>
    <text x="122.5" y="48" text-anchor="middle" class="sub">Linear(32 → 7) → Margin {-3 .. +3}</text>
    <rect x="15" y="60" width="215" height="26" rx="4" fill="#ffffff" stroke="#fed7aa" stroke-width="1" />
    <text x="122.5" y="77" text-anchor="middle" font-size="10px" font-weight="600" fill="#c2410c">Loss: Cross-Entropy (weight λ = 0.35)</text>
  </g>

  <!-- Converge into Addition Node with Clean Clearance -->
  <path d="M 790 75 H 825 V 136" fill="none" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />
  <path d="M 790 225 H 825 V 164" fill="none" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Addition Circle Node -->
  <circle cx="825" cy="150" r="14" fill="#ffffff" stroke="#0f172a" stroke-width="1.5" />
  <text x="825" y="155.5" text-anchor="middle" font-size="16px" font-weight="700" fill="#0f172a">⊕</text>

  <!-- Arrow from Circle to Joint Loss Block -->
  <line x1="839" y1="150" x2="870" y2="150" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Joint Loss Container -->
  <g transform="translate(875, 95)">
    <rect width="170" height="110" rx="8" fill="#ede9fe" stroke="#7c3aed" stroke-width="1.3" />
    <text x="85" y="28" text-anchor="middle" font-size="12px" font-weight="700" fill="#6d28d9">Joint Training Loss</text>
    <text x="85" y="52" text-anchor="middle" class="math">ℒ_total = ℒ_1X2 +</text>
    <text x="85" y="69" text-anchor="middle" class="math">0.35 · ℒ_margin</text>
    <text x="85" y="91" text-anchor="middle" font-size="9px" fill="#5b21b6">Margin 0 reinforces draws</text>
  </g>
</svg>'''

SVG_CALIBRATION = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 980 350" width="100%" height="100%">
  <defs>
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;display=swap');
      text { font-family: 'Inter', system-ui, -apple-system, sans-serif; }
      .title { font-size: 13px; font-weight: 700; fill: #0f172a; }
      .sub { font-size: 11px; font-weight: 500; fill: #334155; }
      .desc { font-size: 9.5px; font-weight: 400; fill: #64748b; }
      .math { font-family: "Cambria Math", "Times New Roman", serif; font-style: italic; font-size: 12.5px; fill: #0f172a; }
    </style>
    <marker id="arr" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="6" markerHeight="6" orient="auto">
      <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#0f172a" />
    </marker>
  </defs>

  <!-- Top Input: Raw Ensemble Logits -->
  <g transform="translate(280, 15)">
    <rect width="420" height="50" rx="8" fill="#f8fafc" stroke="#94a3b8" stroke-width="1.2" />
    <text x="210" y="24" text-anchor="middle" class="title">Raw Ensemble Logits [z_H, z_D, z_A]</text>
    <text x="210" y="40" text-anchor="middle" class="desc">CatBoost (Oblivious) · XGBoost · LightGBM · MatchOrdinalNet</text>
  </g>

  <!-- Arrow Top -> Center -->
  <line x1="490" y1="65" x2="490" y2="90" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Center: Temperature Scaling -->
  <g transform="translate(235, 95)">
    <rect width="510" height="85" rx="8" fill="#e0f2fe" stroke="#0284c7" stroke-width="1.3" />
    <text x="255" y="26" text-anchor="middle" class="title">Post-Hoc Temperature Scaling (T* = 1.0533)</text>
    <text x="255" y="47" text-anchor="middle" class="math">z_cal = z / 1.0533    ⟹    P = Softmax(z_cal)</text>
    <rect x="25" y="58" width="460" height="20" rx="4" fill="#ffffff" stroke="#bae6fd" stroke-width="0.8" />
    <text x="255" y="72" text-anchor="middle" font-size="10px" font-weight="600" fill="#0369a1">
      Softens overconfidence · Cuts Expected Calibration Error: 0.0821 → 0.0343
    </text>
  </g>

  <!-- Manhattan Split from Center to Dual Tracks -->
  <path d="M 490 180 V 205 H 250 V 225" fill="none" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />
  <path d="M 490 180 V 205 H 730 V 225" fill="none" stroke="#0f172a" stroke-width="1.4" marker-end="url(#arr)" />

  <!-- Track 1: Calibrated Probabilities -->
  <g transform="translate(50, 230)">
    <rect width="400" height="105" rx="8" fill="#dcfce7" stroke="#16a34a" stroke-width="1.3" />
    <text x="200" y="24" text-anchor="middle" class="title">Track 1: Calibrated Probabilities</text>
    <text x="200" y="44" text-anchor="middle" class="sub">Fair Probabilities: [ P(H),  P(D),  P(A) ]</text>
    <rect x="15" y="54" width="370" height="42" rx="4" fill="#ffffff" stroke="#bbf7d0" stroke-width="0.8" />
    <text x="25" y="70" font-size="10px" font-weight="600" fill="#15803d">✓  ECE = 0.0343 (Reliable confidences, outperforms market 0.0490)</text>
    <text x="25" y="86" font-size="9.5px" fill="#475569">Used for probabilistic risk assessment &amp; tactical simulations</text>
  </g>

  <!-- Track 2: Decision Policy -->
  <g transform="translate(530, 230)">
    <rect width="400" height="105" rx="8" fill="#ffedd5" stroke="#ea580c" stroke-width="1.3" />
    <text x="200" y="24" text-anchor="middle" class="title">Track 2: Decision-Theoretic Policy</text>
    <text x="200" y="44" text-anchor="middle" class="math">Pick = argmax [ P_H ,  α · P_D ,  P_A ]   with  α = 1.70</text>
    <rect x="15" y="54" width="370" height="42" rx="4" fill="#ffffff" stroke="#fed7aa" stroke-width="0.8" />
    <text x="25" y="70" font-size="10px" font-weight="600" fill="#c2410c">✓  Recovers Draw Recall from 0% to 18% (Macro F1 = 37.78%)</text>
    <text x="25" y="86" font-size="9.5px" fill="#475569">Compensates for 23% base-rate rarity during discrete match picks</text>
  </g>
</svg>'''

with open(os.path.join(SVG_DIR, "vision_pipeline.svg"), "w", encoding="utf-8") as f:
    f.write(SVG_VISION)

with open(os.path.join(SVG_DIR, "model_architecture.svg"), "w", encoding="utf-8") as f:
    f.write(SVG_MODEL)

with open(os.path.join(SVG_DIR, "calibration_pipeline.svg"), "w", encoding="utf-8") as f:
    f.write(SVG_CALIBRATION)

print("SVG files written successfully.")
