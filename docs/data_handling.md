# Data handling

samegrid has not been reviewed for use with clinical data. Follow the rules of your own organisation before you use it on data about people. This page describes what the code does. It makes no claim about meeting any law.

## Never committed

- Raw ship positions, ship numbers and ship names
- The gridded days, which hold hashed ship numbers
- The hash key
- The cell table from GEO, including droplet codes, patient codes and cell positions
- The file of the large cohort from CELLxGENE
- Files opened in the app

Downloaded data goes to `data/`, which git ignores. The published results hold t, p-values, maps, ships and positions per day, and cells per patient. Patients are numbered 0 to 7 in them. For the large cohort, they hold sums over groups and the number of cells per person with the group and the processing cohort, without patient codes.

## Ship data

The data is pseudonymised, not anonymised. The raw files hold ship numbers and names, so keep them private and delete them when you are done. Ship numbers are replaced with a keyed hash when a file is read, and names are not used. The key is random and is deleted when the run is complete. After a failed run it stays in `data/`, so the run can continue. Someone with the original public data could still recognise a ship from where and when it sailed.

Map cells with fewer than 5 ships are hidden in the published maps.

## Cell data

The cells come from a public dataset, [GEO GSE96583](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE96583). The script downloads the table and checks that it has not changed. The large cohort comes from [CELLxGENE](https://cellxgene.cziscience.com/collections/436154da-bcf1-4130-9c8b-120ff9a888f2) under CC BY 4.0. Only the labels and the 2D map are read, never the gene counts.

## The app

The app runs on your own computer. Started from the project folder, it only accepts connections from that computer. It reads the uploaded file in memory and does not write it to disk. Usage statistics in Streamlit are switched off. It has no login, so do not put it on a shared server.

## The app in the browser

[The page](https://imannoorbakhsh.github.io/samegrid/demo/) runs the same app with [stlite](https://github.com/whitphx/stlite), which starts Python inside the browser. Your file is not uploaded. This was tested in Chrome and Firefox with [demo/check.mjs](../demo/check.mjs):

- All traffic went through a proxy that counts bytes. After a file of 383,674 bytes was opened, fewer than 100 bytes left the computer. They closed old connections.
- The same files gave the same results with the network switched off.
- The page has a rule that only lets it connect to its own site and to the places that Python comes from.

Loading the page downloads about 30 MB from GitHub Pages, jsDelivr and PyPI. Like any website, they can see your address and that you opened the page. The page is not reviewed for clinical data either. For data about people, follow the rules of your organisation.
