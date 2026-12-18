# IDT_oligo_history_report_mining
Python scripts to extract data from downloaded IDT Oligo History Reports for primers/oligonucleotides.

-----

Note that this repo is meant to work along with the Jupyter Notebooks in [my repo 'IDT spec sheet mining to make a spreadsheet of primers/oligonucleotides'](https://github.com/fomightez/idt_spec_sheet_processing). The only reason the Jupyter notebooks for making an initial primer list, or **more importatnly updating your lab's primer list going forward**, are there is simply because that route was developed in the first steps since I had a lot of old spec sheets to handle.

While OCR is good, it is not perfect and you should stick with IDT Oligo History Report mining when you can. The approach in this repo, in particular `idt_primer_download_miner.py`, enables data mined from downloaded Oligo History Reports to easily be combined with those mined from spec sheets, see ['IDT spec sheet mining to make a spreadsheet of primers/oligonucleotides']((https://github.com/fomightez/idt_spec_sheet_processing)) reference above. In fact, see the notebook there for updating your lab's primer list with data collected by mining the IDT Oligo History Reports, and/or spec sheets. Or, also see a related notebook there if you just want to use the mined data to make your first primer list/spreadsheet.


## Related

[IDT spec sheet mining to make a spreadsheet of primers/oligonucleotides](https://github.com/fomightez/idt_spec_sheet_processing) - will mine scanned spec sheets you may have if you ordered your primers/oligonucleotides from [Integrated DNA Technology (IDT)](https://www.idtdna.com/) and don't have access to the 'Oligo History Report' for such orders now, and then combines the mined data into a spreadsheet/text table you can use going forward as your laboratory's primer listing. Then let's you mine more scanned later and continue to combine to keep updating as more spec sheets are found. Mining the 'Oligo History Report' you can can get for current orders is the way to go for collecting those details, see 'IDT Oligo History Report mining for making lab primer lists' below for dealing with orders placed.
