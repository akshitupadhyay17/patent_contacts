# Banner Witcoff Employees Scraper

This Scrapy project extracts Banner Witcoff people profiles and exports the data to an Excel file using pandas and openpyxl.

## Install dependencies

```bash
cd "/Users/akshitupadhyay/Desktop/Patent Contacts/banner_witcoff_scraper"
pip install -r requirements.txt
python3 -m playwright install chromium
```

## Run the spider

```bash
cd "/Users/akshitupadhyay/Desktop/Patent Contacts/banner_witcoff_scraper"
scrapy crawl people -O banner_witcoff_employees.xlsx
```

The result will be written to `banner_witcoff_employees.xlsx` with columns:
- Name
- Job Role
- Email
- Phone Number
- Office
- Services / Practice Areas
- Profile URL
