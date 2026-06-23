from scrapy.exporters import BaseItemExporter
import pandas as pd


class PandasExcelItemExporter(BaseItemExporter):
    def __init__(self, file, **kwargs):
        super().__init__(**kwargs)
        self.file = file
        self.items = []

    def export_item(self, item):
        self.items.append(dict(item))

    def finish_exporting(self):
        columns = [
            "Name",
            "Job Role",
            "Email",
            "Phone Number",
            "Office",
            "Services / Practice Areas",
            "Profile URL",
        ]
        df = pd.DataFrame(self.items)
        df = df.rename(columns={
            "name": "Name",
            "job_role": "Job Role",
            "email": "Email",
            "phone_number": "Phone Number",
            "office": "Office",
            "services_practice_areas": "Services / Practice Areas",
            "profile_url": "Profile URL",
        })
        df = df.reindex(columns=columns)
        df.fillna("", inplace=True)
        df.to_excel(self.file, index=False, engine="openpyxl")
