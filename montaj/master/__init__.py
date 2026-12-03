"""Master Editing & Production System — mövcud `montaj` paketinin üstündə ayrıca təbəqə.

Mövcud montaj kodu (session, render, verify…) dəyişmir. Bu paket yalnız əlavə edir:
  errorlib  — Editing Error Library (düzəlişlərin qeydi və təsdiqlənmiş qaydaların tətbiqi)
  repurpose — istifadə edilməmiş materialın analizi (11 kateqoriya) və kontakt şəkli
  metadata  — Content Planner üçün strukturlaşdırılmış kontent təsnifatı
  handoff   — 01–10 təhvil qovluqları, manifest, işlənmiş fayl reyestri, Drive planı, yekun hesabat
İstifadə: python -m montaj.master <errors|repurpose|meta|handoff|ledger> ...
"""
