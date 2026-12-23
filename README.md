# IDT_oligo_history_report_mining
Python scripts to extract data from downloaded IDT Oligo History Reports for primers/oligonucleotides.

-----

Note that this repo is meant to work along with the Jupyter Notebooks in [my repo 'IDT spec sheet mining to make a spreadsheet of primers/oligonucleotides'](https://github.com/fomightez/idt_spec_sheet_processing). The only reason the Jupyter notebooks for making an initial primer list, or **more importatnly updating your lab's primer list going forward**, are there is simply because that route was developed in the first steps since I had a lot of old spec sheets to handle.

While OCR is good, it is not perfect and you should stick with IDT Oligo History Report mining when you can. The approach in this repo, in particular `idt_primer_download_miner.py`, enables data mined from downloaded Oligo History Reports to easily be combined with those mined from spec sheets, see ['IDT spec sheet mining to make a spreadsheet of primers/oligonucleotides']((https://github.com/fomightez/idt_spec_sheet_processing)) reference above. In fact, see the notebook there for updating your lab's primer list with data collected by mining the IDT Oligo History Reports, and/or spec sheets. Or, also see a related notebook there if you just want to use the mined data to make your first primer list/spreadsheet.

-----

## Demonstration

You can see a demonstration of the main script here, `idt_primer_download_miner.py`, by going to [here](https://github.com/fomightez/idt_spec_sheet_processing) and following the 'HOW-to-USE GUIDE' there to run `Updating_primer_list_with_data_from_scanned_IDT_Spec_Sheets.ipynb` detailed there. The main script here, `idt_primer_download_miner.py`, gets used in the course of that to add data from downloaded Oligo History reports to the established primer list.

-------

### Details of the software components

The guidance above should be sufficient for most users. This section is meant for those more curious and/or troubleshooting.

These scripts are meant for mining Oligo History Reports downloaded from IDT and compare them to results from those mined from spec sheets. Most users are only going to be interested in `idt_primer_download_miner.py` that gets used in the notebook for updating your primer lists, see `Updating_primer_list_with_data_from_scanned_IDT_Spec_Sheets.ipynb` in ['IDT spec sheet mining to make a spreadsheet of primers/oligonucleotides']((https://github.com/fomightez/idt_spec_sheet_processing))

The scripts:
- `idt_primer_download_miner.py`- script that mines details from downloaded IDT Oligo History Reports. This script produces a `.csv` file with many details about the primers and how and from where they were mined. There will be one `.csv` produced per set of `.pdf` files of the spec sheets.
- `mine_idt_primer_download_simply.py` - a simple miner of the downloaded IDT Oligo History Reports that just gets sequence and name and length and Tm and makes a TSV for each oligo. This is only a utility for me to collect information into a primer list/spreadsheet quickly, as what is produced is not directly easily intergrated with established primers lists. For integration, you want  `idt_primer_download_miner.py.
- `compare4ordered_spec_sheet-derivedVSdownloadedDataSheet.py` - is a utility script I used to compare the results I got from scanned spec sheets vs. what was mined using `mine_idt_primer_download_simply.py` from the downloaeed IDT OLigo History reports. It was for checking results to make sure I was aware where OCR failed and could fix the established primer list I had earlier made with only OCR.

Check on and then add note about duplex handling .... <--- TO DO still


## Related

[IDT spec sheet mining to make a spreadsheet of primers/oligonucleotides](https://github.com/fomightez/idt_spec_sheet_processing) - will mine scanned spec sheets you may have if you ordered your primers/oligonucleotides from [Integrated DNA Technology (IDT)](https://www.idtdna.com/) and don't have access to the 'Oligo History Report' for such orders now, and then combines the mined data into a spreadsheet/text table you can use going forward as your laboratory's primer listing. Then let's you mine more scanned later and continue to combine to keep updating as more spec sheets are found. Mining the 'Oligo History Report' you can can get for current orders is the way to go for collecting those details, see 'IDT Oligo History Report mining for making lab primer lists' below for dealing with orders placed.
