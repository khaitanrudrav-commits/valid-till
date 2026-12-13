# Valid Till
 
**After the headlines: is your hospital's paperwork still valid?**
 
Search Delhi hospital registration and fire safety certificate records in one place.
 
**Live site:** https://valid-till-cqvmrpfapgvugqtzypdllk.streamlit.app/ - try searching `Kids Clinic India Limited`
 
> The data is incomplete. It is not proof that a hospital does or does not comply. "Not found in our dataset" does not mean "unregistered" or "unsafe".
 
## The headline
 
In May 2024, a fire at Baby Care New Born Hospital in Vivek Vihar, Delhi, killed several newborns. [Its registration had reportedly expired that March](https://scroll.in/latest/1068428/scroll_in), and [the Delhi Fire Service had no record of a fire NOC](https://www.tribuneindia.com/news/delhi/delhi-govt-directs-private-state-run-hospitals-to-submit-fire-audit-report-by-june-8-health-minister-saurabh-bharadwaj-625367) (the health minister said a building of that height did not need one).
 
## After the headline
 
- An Anti-Corruption Branch inspection that followed [reported, in an interim list of 65 nursing homes, 34 without a fire NOC and 17 without a valid licence](https://theprint.in/india/after-vivek-vihar-tragedy-delhi-acb-probe-finds-34-nursing-homes-with-no-fire-noc-17-without-licence/2132540/).
- In April 2025, [The Patriot reported](https://thepatriot.in/cover-story/delhi-how-hospitals-are-sleepwalking-into-fire-disasters-68137) that only 209 hospital and nursing home buildings held a valid Fire Safety Certificate. Health Department data showed 1,196 nursing homes. These two counts are not like for like, and [some smaller nursing homes do not need a certificate](https://portal.nabh.co/Announcement/Notification%20Regarding%20the%20Applicability%20of%20Fire%20Safety%20Compliance%20Certificates.pdf).
 
## Why it matters
 
A family choosing a hospital can easily see its location and reviews. It is much harder to see whether its registration is still listed as valid, or whether a fire certificate is on record.
 
## Who else is working on it
 
The health directorate publishes [a list of registered nursing homes](https://dgehs.delhi.gov.in/dghs/nursing-home-cell), and the Delhi Fire Service issues certificates. However while trying to find an easy to access public portal, we did not come upon any.
 
## What we built
 
- Search by hospital name, area or PIN code, including close spellings
- Registration validity as listed by DGHS
- Fire certificates we have collected, with calculated end dates
- A "possible match" link only when the PIN code matches and the name and address are similar
 
## What it does not do
 
- It does not inspect hospitals or make them safer on its own
- It does not show live government data
- It covers only a small number of fire certificates
 
## Would this exist if we had not built it?
 
Untidy records across multiple sites across the internet? Yes. A user friendly place to format it so people actually know wether they are actually safe? No
 
## Evidence and limits
 
- Registration records: 1,177, from a published DGHS PDF. Newer lists may exist.
- Fire certificates: 15, collected by hand
- Certificate end dates are calculated, using a rule we have not verified
- Scanned certificates are read with OCR, which can misread text
 
## How it works
 
Python, Pandas, pdfplumber, Tesseract OCR, RapidFuzz and Streamlit.
 
```
pip install -r requirements.txt
streamlit run app.py
```
 
## Next steps
 
Update to the newest registration list, add more certificates, and test with real users.
 
## Project history

- [Research and failed attempts](https://github.com/khaitanrudrav-commits/VSMK)
- [Google colab link with trials](https://colab.research.google.com/drive/1zUYO_RHJFZ_DDayHqsuhT7iXlJYWa_SD?usp=sharing)
 
## AI use
 
Claude and Codex helped with this project, in writing the app code. 
 
