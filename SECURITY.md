# Security

## Report a problem

Please do not write about a security problem in a public issue. Open the **Security** tab of this repository and choose **Report a vulnerability**. Only the maintainer can read the report.

If that button is missing, open an issue that only asks for a private contact, without any details.

Say which version you used, what happens and how to repeat it. Do not send patient data. samegrid is AI-assisted and maintained by one person, so there is no promised response time. Only the newest version gets fixes.

## Known findings in other packages

A monthly check looks up the locked packages in a public list of known security problems. Last checked on 27 December 2026.

- **Packages you get when you install samegrid, with or without its extras:** one finding, CVE-2026-137940 in pillow, with no fixed version yet. It is ignored in the check, because samegrid does not use the affected part (`PIL.ImageMath`).
- **Development and Snakemake tools:** these have known findings that are not fixed, 13 in virtualenv 21.14.5 and 2 in docutils 0.22.4. Fixed versions exist, but the newest Snakemake (9.27.2) does not allow them. You only get these tools if you work on samegrid or rebuild the results with Snakemake. The check lists every finding and does not fail because of them.

- **The app in the browser:** `demo/index.html` loads fixed versions of stlite, Pyodide and Python packages from jsDelivr and PyPI. The monthly check and Dependabot do not cover them. They are updated by hand.

The details are in the runs of the [audit workflow](.github/workflows/audit.yml).

## Clinical and patient data

samegrid has not been reviewed for clinical data or for data that can identify patients. Do not use it on such data without approval from your own organisation. See [data handling](docs/data_handling.md) for what the code does with files.

The app has no login. Run it on your own computer and not on a shared server.
