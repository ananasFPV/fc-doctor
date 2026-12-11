"""Перевірка колізій між деталями у зібраному стані."""
import itertools, fc_doctor as F
parts = [(n, b.val()) for n, b, *_ in F.build_parts()]
bad = 0
for (a, A), (b, B) in itertools.combinations(parts, 2):
    if a == "main_pcb" and b in F.electronics().keys(): pass
    try:
        v = A.intersect(B).Volume()
    except Exception as e:
        v = -1
    if abs(v) > 0.5:
        bad += 1; print(f"{a:15s} x {b:15s} {v:8.1f} мм3")
print("колізій:", bad)
