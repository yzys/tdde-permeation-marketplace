# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import Optional

import numpy as np
from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D


def render_mol_svg(smiles: str, atom_weights: Optional[np.ndarray] = None, width: int = 340, height: int = 220) -> str:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return ""
    try:
        drawer = rdMolDraw2D.MolDraw2DSVG(width, height)
        opts = drawer.drawOptions()
        opts.clearBackground = False
        if atom_weights is not None and len(atom_weights) >= mol.GetNumAtoms():
            w = np.asarray(atom_weights[: mol.GetNumAtoms()], dtype=float)
            span = max(float(w.max() - w.min()), 1e-6)
            norm = (w - float(w.min())) / span
            hl_atoms = list(range(mol.GetNumAtoms()))
            hl_colors = {}
            hl_radii = {}
            for i, val in enumerate(norm):
                # Soft blue (low attention) -> warm coral/orange (high attention)
                if val >= 0.55:
                    alpha = min(1.0, (val - 0.45) / 0.55)
                    hl_colors[i] = (0.98, 0.45 + 0.35 * (1.0 - alpha), 0.35 + 0.45 * (1.0 - alpha))
                    hl_radii[i] = 0.25 + 0.25 * alpha
                else:
                    hl_colors[i] = (0.85, 0.93, 0.99)
                    hl_radii[i] = 0.20
            rdMolDraw2D.PrepareAndDrawMolecule(
                drawer, mol, highlightAtoms=hl_atoms, highlightAtomColors=hl_colors, highlightAtomRadii=hl_radii
            )
        else:
            rdMolDraw2D.PrepareAndDrawMolecule(drawer, mol)
        drawer.FinishDrawing()
        return drawer.GetDrawingText()
    except Exception:
        return ""

