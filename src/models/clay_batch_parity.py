"""Strict batch-shape diagnostic primitives. No IO, weights, training or tolerance changes."""
import numpy as np

ATOL=RTOL=1e-5
CANDIDATES=(1,2,4,8,16,32,64)


def compare(actual,reference):
    a,b=np.asarray(actual),np.asarray(reference)
    if a.shape!=b.shape or a.size==0 or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Parity arrays must have the same finite nonempty shape')
    difference=np.abs(a.astype(np.float64)-b.astype(np.float64))
    allowed=ATOL+RTOL*np.abs(b.astype(np.float64))
    ratio=difference/allowed
    worst=np.unravel_index(int(np.argmax(ratio)),a.shape)
    return dict(passed=bool(np.all(difference<=allowed)),maximum_absolute_difference=float(difference.max()),
        exceeding_values=int(np.sum(difference>allowed)),values=int(a.size),
        maximum_tolerance_ratio=float(ratio[worst]),worst_index=list(map(int,worst)),
        worst_actual=float(a[worst]),worst_reference=float(b[worst]),atol=ATOL,rtol=RTOL)


def chunks(pixels,valid,encoder,torch,size,*,encode_function=None):
    from src.models.clay_acceptance import encode
    from src.models.clay_adapter import pool_tokens
    if size not in CANDIDATES:raise ValueError('Unspecified batch size')
    if pixels.shape[1:]!=(6,128,128) or pixels.dtype!=np.float32 or valid.shape!=(len(pixels),128,128) or valid.dtype!=bool:
        raise ValueError('Malformed normalized engineering inputs')
    forward=encode if encode_function is None else encode_function
    output=[]
    for start in range(0,len(pixels),size):
        tokens=forward(encoder,pixels[start:start+size],torch,'cuda')
        for j,token in enumerate(tokens):output.append(pool_tokens(token,valid[start+j])[0])
    return np.stack(output).astype(np.float32)


def seasonal(vectors,cell_indices,cells):
    return {ci:vectors[np.asarray(cell_indices)==ci].mean(axis=0,dtype=np.float64).astype(np.float32)
            for ci in range(cells) if np.sum(np.asarray(cell_indices)==ci)>=4}


def select_batch(rows):
    passing=[r['size'] for r in rows if r['all_date_vectors_passed'] and r['all_season_means_passed']
             and r['permutation_passed']]
    if not passing:raise ValueError('No batch size satisfies the unchanged reference gates')
    return max(passing)
