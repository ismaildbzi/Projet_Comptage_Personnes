"""Compare les totaux détectés aux annotations manuelles."""
import pandas as pd


def evaluer(entrees, sorties, reference_entrees, reference_sorties):
    lignes = []
    for sens, pred, ref in [('entrees', entrees, reference_entrees),
                            ('sorties', sorties, reference_sorties)]:
        if ref < 0:
            raise ValueError('Les références doivent être positives ou nulles')
        lignes.append({'sens': sens, 'automatique': pred, 'manuel': ref,
                       'ecart_absolu': abs(pred-ref),
                       'erreur_pct': 100*abs(pred-ref)/ref if ref else float('nan')})
    return pd.DataFrame(lignes)
