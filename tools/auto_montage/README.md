# auto_montage: talking-head videolar üçün avtomatik kəsim, kadraj və yoxlama

Hər videoda eyni düzəlişləri əl ilə təkrarlamamaq üçün yazılıb.

| Modul | Nə edir |
|---|---|
| `align.py` | Ssenari mətnini səslə uyğunlaşdırır və hər sözün dəqiq vaxtını tapır (MMS CTC forced alignment, Azərbaycan dili, rəqəmlər sözə çevrilir). |
| `autocut.py` | Sözün həqiqi sonunu tapır: s/ş/z/r/k ilə bitən sözlərin səssiz quyruğu saxlanılır, sönmədən sonra başlayan küy nəfəs sayılır. Sözlər arasındakı nəfəsi, "a / aha / ım" kimi tərəddüd səslərini və uzun pauzaları kəsir, təbii pauzaları saxlayır. |
| `pose.py` | MediaPipe ilə göz, ağız və çiyin nöqtələrini, divar xətlərindən əyilmə bucağını, üz rənginə görə dekoltenin alt nöqtəsini tapır. |
| `frame.py` | Kadrajı (gözlər kadrın 38%-ində, belə qədər), düzəliş bucağını, kartın yerini və ölçüsünü, alt yazının şriftini, enini və yerini hesablayır. |
| `mms_asr.py` | Meta MMS-1b-all nitq tanıma (Azərbaycan adapteri). Eşitdiyini hərfbəhərf yazır və çox vaxt Whisper-in atdığı "a", "ım", "hə" səslərini saxlayır. |
| `stray.py` | Ssenaridəki heç bir sözə aid olmayan səsli parçaları tapır. Nə Whisper-in, nə də MMS-in eşitmədiyi zəif "aha" kimi səsləri tutur. |
| `qa.py` | Çıxış səsini ASR ilə ssenari ilə müqayisə edir: itən söz, yarımçıq söz və artıq səs (aha, a) varmı. |
| `run.py` | Bir əmrlə montaj edir və avtomatik yoxlayır: səs, 2 sətir qaydası, əyilmə, kadraj, dekoltenin örtülməsi. Nəticə KEÇDİ və ya XƏTA olur. |

Modellər:
- `MahmoudAshraf/mms-300m-1130-forced-aligner` (HF)
- Silero VAD
- MediaPipe `pose_landmarker_full.task`
- faster-whisper `large-v3-turbo`
- Meta MMS `facebook/mms-1b-all` (`azj-script_latin`)

Asılılıqlar: `pip install silero-vad uroman git+https://github.com/MahmoudAshraf97/ctc-forced-aligner.git`

Müştəriyə aid parametrlər və mənbə fayllar repoda saxlanmır.
