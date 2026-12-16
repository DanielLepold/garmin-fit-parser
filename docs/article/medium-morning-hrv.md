# A free recovery check at home: morning HRV with a Garmin and a chest strap

### The studies measured in the morning with a chest strap. Here is how to do the same at home, and what the numbers tell you.

In my [previous article](https://medium.com/@daniel.lepold/using-garmin-hrv-to-guide-training-an-evidence-based-method-095e203a3177) I described a rule set that turns Garmin's nightly HRV into daily training decisions. In the limitations section I admitted a gap: most HRV studies measured in the morning with a chest strap, while Garmin measures overnight at the wrist.

This article closes that gap. It shows how to do what the studies did with equipment many runners already own: a six-minute seated measurement after waking, recorded by a Garmin watch and a chest strap, and analysed with a small open-source tool. It costs nothing extra, and instead of a single number you get the raw beat-to-beat data.

The constraint is the same as last time: every threshold comes from a published study. Where the tool makes a practical choice of its own, I say so.

## Why a morning measurement with a chest strap

Kiviniemi et al. (2007), one of the first studies to guide endurance training day by day with HRV, used a measurement taken every morning. Nuuttila et al. (2024) compared morning and nocturnal measurements in recreational runners. The two correlated well at baseline, but they did not always respond the same way to two weeks of hard training. If you want to apply rules from the morning studies, it makes sense to measure the way they did.

A chest strap picks up the heart's electrical signal, so it times each beat precisely. Plews et al. (2017) found that RMSSD from a chest strap (Polar H7) agreed with an ECG closely enough for this kind of monitoring.

There is also a practical reason. With **Log HRV** switched on, a Garmin watch writes every beat the chest strap sends into the activity file. The optical wrist sensor does not, so a wrist-only file has no beat-to-beat data at all. With the strap, the raw intervals are yours, and you can analyse them however you like.

## The six-minute protocol

1. Once: on the watch, turn on Settings > System > Advanced > Data Recording > **Log HRV** (the path varies a little between models), and pair the chest strap.
2. Every morning, right after waking and the bathroom, before coffee and before the phone: moisten the strap's electrodes, put it on and sit down.
3. Start an ordinary indoor activity, such as *Other* or *Cardio*. Not a Health Snapshot.
4. Sit still and breathe normally for about six and a half minutes, then save the activity.

The tool skips the first minute, while heart rate settles after sitting down, and analyses the next five. Five minutes is the standard length of a short-term HRV recording (Task Force, 1996). One minute of settling is enough for lnRMSSD: Flatt and Esco (2016) found that every one-minute segment of the first five agreed closely with minutes five to ten, and Krejčí et al. (2018) put the minimum at 60 seconds for endurance athletes. Both studies measured lying down, so for a seated measurement the minute is a reasonable extrapolation rather than a tested value.

Do it the same way every day: same time, same chair, same position. HRV changes with posture, and the method compares each morning with your own previous mornings, so consistency matters more than the exact setup.

One practical lesson from my first test: the strap's battery was low, and after about five minutes the watch stopped receiving beats. Garmin filled the rest of the file with 5000 ms placeholder values. The tool treats those as missing data, but a fresh battery and wet electrodes avoid the problem altogether.

## Cleaning the beats

![](../figures/poincare-artefacts.png)

*A synthetic five-minute recording with three faulty beats (orange). The numbers are computed after correction.*

A single wrong beat matters more than you would expect. RMSSD is built from the differences between consecutive beats, so one missed beat creates two large differences. In the synthetic example above, three faulty beats out of about 280 raise RMSSD from 44 ms to 75 ms. After correction it is back to 44 ms. My own first test recording showed the same thing: five flagged beats out of 322 had doubled RMSSD.

The tool cleans the series in two steps. First it drops values outside 300 to 2000 ms, which cannot be real beats at rest. Then it classifies every remaining beat with the algorithm of Lipponen and Tarvainen (2019) as normal, ectopic, missed, extra, or part of a long-short pair, and corrects the ones that are not normal. The implementation comes from the open-source NeuroKit2 library (Makowski et al., 2021).

A recording is rejected if more than 5 % of its beats needed correction, or if less than 240 seconds of usable data remain. Both limits are my own choices. With that much correction, or that little data, the number says more about the recording than about you.

## Reading the Poincaré plot

![](../figures/poincare-example.png)

*A Poincaré plot from a synthetic morning recording. Each point is one beat plotted against the next one.*

A Poincaré plot puts each RR interval on the x axis and the next one on the y axis. If two consecutive beats are equally long, the point lies on the dashed identity line.

The ellipse summarises the cloud; it is drawn at twice SD1 and SD2, so it encloses most of the points. Its width across the line reflects SD1, the beat-to-beat changes. Its length along the line reflects SD2, the slower changes over the recording. Brennan et al. (2001) showed that SD1 is exactly RMSSD divided by √2, so the plot adds no new information to the decision. What it adds is a quality check you can see at a glance.

![](../figures/poincare-rested-vs-tired.png)

*Two synthetic mornings on the same axes. The position of the cloud shows heart rate; its width shows beat-to-beat variability.*

In this illustration the rested morning's cloud sits further up and to the right (slower heart rate) and is wider (more variability). The tired morning's cloud has moved towards faster heart rates and shrunk into a small, round ball: both SD1 and SD2 are low. Mourot et al. (2004) described this narrow pattern in overtrained athletes; a single tired morning is usually less extreme. Faulty beats show up as points far from the cloud, and a recording in which you moved or talked looks smeared. The tool uses the same axes every day, 500 to 1500 ms, so plots from different days can be compared side by side.

## From one morning to a decision

The decision follows the same rules as in my previous article, applied to morning values.

HRV is tracked as lnRMSSD, the natural log of RMSSD, as is standard in the literature. Each morning is compared with a personal band: the mean ± 0.5 SD of the previous four weeks, today excluded, which is the band used by Nuuttila et al. (2022). The band needs at least 14 measurements. Before that, the method has nothing to say and you train by feel.

The 7-day rolling mean needs at least three valid mornings in the week. Plews et al. (2014) found that three randomly chosen measurements per week are enough for a valid weekly mean, so a missed morning now and then is not a problem.

Combining this morning's value with the 7-day mean (Kiviniemi et al., 2007; Plews et al., 2012, 2013) gives the same four outcomes as before:

- **This morning and the 7-day mean both below the band:** rest, mobility, or very easy (Z1) work for under 45 minutes.
- **The 7-day mean below the band, whatever this morning shows:** easy only. Z1 to Z2, technique, light strength.
- **This morning below the band, the 7-day mean normal:** also easy only, no intervals.
- **Both within the band:** train as planned, intervals and heavy strength included.

A 7-day mean above the band never upgrades a day. During heavy training, rising HRV can come with overreaching (Le Meur et al., 2013), so the tool adds a warning instead.

![](../figures/trend-example.png)

*Eight weeks of synthetic mornings. Dots are single mornings (red: below the band), the line is the 7-day mean, and the shaded band is the normal range of the previous four weeks.*

On 29 November there is one bad morning. The 7-day mean barely moves, so the advice is easy training without intervals, and the next day is back to normal. From 7 December the low values continue. For two days only the morning value is below the band; from 9 December the 7-day mean follows, and the advice becomes rest or very easy work. On 12 December the morning values are back in the band, but the 7-day mean is still below it, so training stays easy for three more days. On 15 December it is back to plan.

## The tool

The tool is part of my open-source [garmin-fit-parser](https://github.com/DanielLepold/garmin-fit-parser) project. It reads the recording either from a file you export from Garmin Connect (activity > gear icon > *Export Original*) or straight from your account:

```
python main.py hrv --file 1234567890.zip
python main.py hrv --download --days 7
```

For each morning it prints the metrics and the decision, and opens the Poincaré plot and the trend:

```
2026-12-17  accepted  beats 278  artefacts 0.0%
  mean HR 55.8 bpm  RMSSD 43.8 ms  lnRMSSD 3.78  SDNN 44.9 ms
  SD1 31.0 ms  SD2 55.5 ms  SD1/SD2 0.56
  7-day lnRMSSD 3.75 (n=7)  baseline 3.72 (n=26)  band 3.65-3.79
  Train as planned.
```

Every accepted morning is stored in a small CSV file on your own computer. Nothing is uploaded anywhere.

The same goes for your Garmin login. With `--download`, the tool asks for your password (or reads it from an environment variable) and sends it only to Garmin to sign in; it never saves it. After the first sign-in it keeps Garmin's login tokens in a `.garminconnect` folder in your home directory, so you don't need a 2FA code every time. Delete that folder to sign out.

## Limitations

- **Group rules, one person.** The rules come from group studies, and the band is the only part that adapts to you.
- **Different protocols.** The morning studies did not all use the same setup (body position, recording length), so the thresholds approximate what they found rather than reproduce one study exactly.
- **Breathing.** Breathing affects RMSSD, so breathe normally rather than slowly or deeply.
- **My own choices.** The 240-second minimum and the 5 % artefact limit are practical choices, not results from a study. The one-minute settling period comes from studies that measured lying down, not seated.
- **Not validated.** The tool has been tested with synthetic data and my own recordings, not validated in a study.
- **Not a coach or a doctor.** It tells you when your body seems to disagree with your plan. What to do about it is still your call.

If you know a study I missed, or read one of these differently, I'd be glad to hear about it in the comments.

## References

- Brennan M, Palaniswami M, Kamen P (2001). Do existing measures of Poincaré plot geometry reflect nonlinear features of heart rate variability? *IEEE Trans Biomed Eng* 48(11):1342–1347. [doi:10.1109/10.959330](https://doi.org/10.1109/10.959330)
- Flatt AA, Esco MR (2016). Heart rate variability stabilization in athletes: towards more convenient data acquisition. *Clin Physiol Funct Imaging* 36(5):331–336. [PubMed 25754514](https://pubmed.ncbi.nlm.nih.gov/25754514/)
- Kiviniemi AM, Hautala AJ, Kinnunen H, Tulppo MP (2007). Endurance training guided individually by daily heart rate variability measurements. *Eur J Appl Physiol* 101(6):743–751. [doi:10.1007/s00421-007-0552-2](https://doi.org/10.1007/s00421-007-0552-2)
- Krejčí J, Botek M, McKune AJ (2018). Stabilization period before capturing an ultra-short vagal index can be shortened to 60 s in endurance athletes and to 90 s in university students. *PLoS One* 13(10):e0205115. [doi:10.1371/journal.pone.0205115](https://doi.org/10.1371/journal.pone.0205115)
- Le Meur Y, Pichon A, Schaal K, et al. (2013). Evidence of parasympathetic hyperactivity in functionally overreached athletes. *Med Sci Sports Exerc* 45(11):2061–2071. [doi:10.1249/MSS.0b013e3182980125](https://doi.org/10.1249/MSS.0b013e3182980125)
- Lipponen JA, Tarvainen MP (2019). A robust algorithm for heart rate variability time series artefact correction using novel beat classification. *J Med Eng Technol* 43(3):173–181. [doi:10.1080/03091902.2019.1640306](https://doi.org/10.1080/03091902.2019.1640306)
- Makowski D, Pham T, Lau ZJ, et al. (2021). NeuroKit2: A Python toolbox for neurophysiological signal processing. *Behav Res Methods* 53(4):1689–1696. [doi:10.3758/s13428-020-01516-y](https://doi.org/10.3758/s13428-020-01516-y)
- Mourot L, Bouhaddi M, Perrey S, et al. (2004). Decrease in heart rate variability with overtraining: assessment by the Poincaré plot analysis. *Clin Physiol Funct Imaging* 24(1):10–18. [doi:10.1046/j.1475-0961.2003.00523.x](https://doi.org/10.1046/j.1475-0961.2003.00523.x)
- Nuuttila OP, Nummela A, Korhonen E, Häkkinen K, Kyröläinen H (2022). Individualized endurance training based on recovery and training status in recreational runners. *Med Sci Sports Exerc* 54(10):1690–1701. [doi:10.1249/MSS.0000000000002968](https://doi.org/10.1249/MSS.0000000000002968)
- Nuuttila OP, Kyröläinen H, Kokkonen VP, Uusitalo A (2024). Morning versus nocturnal heart rate and heart rate variability responses to intensified training in recreational runners. *Sports Med Open* 10:120. [doi:10.1186/s40798-024-00779-5](https://doi.org/10.1186/s40798-024-00779-5)
- Plews DJ, Laursen PB, Kilding AE, Buchheit M (2012). Heart rate variability in elite triathletes, is variation in variability the key to effective training? A case comparison. *Eur J Appl Physiol* 112(11):3729–3741. [doi:10.1007/s00421-012-2354-4](https://doi.org/10.1007/s00421-012-2354-4)
- Plews DJ, Laursen PB, Stanley J, Kilding AE, Buchheit M (2013). Training adaptation and heart rate variability in elite endurance athletes: opening the door to effective monitoring. *Sports Med* 43(9):773–781. [doi:10.1007/s40279-013-0071-8](https://doi.org/10.1007/s40279-013-0071-8)
- Plews DJ, Laursen PB, Le Meur Y, Hausswirth C, Kilding AE, Buchheit M (2014). Monitoring training with heart-rate variability: how much compliance is needed for valid assessment? *Int J Sports Physiol Perform* 9(5):783–790. [doi:10.1123/ijspp.2013-0455](https://doi.org/10.1123/ijspp.2013-0455)
- Plews DJ, Scott B, Altini M, Wood M, Kilding AE, Laursen PB (2017). Comparison of heart-rate-variability recording with smartphone photoplethysmography, Polar H7 chest strap, and electrocardiography. *Int J Sports Physiol Perform* 12(10):1324–1328. [doi:10.1123/ijspp.2016-0668](https://doi.org/10.1123/ijspp.2016-0668)
- Task Force of the European Society of Cardiology and the North American Society of Pacing and Electrophysiology (1996). Heart rate variability: standards of measurement, physiological interpretation and clinical use. *Circulation* 93(5):1043–1065. [doi:10.1161/01.CIR.93.5.1043](https://doi.org/10.1161/01.CIR.93.5.1043)
