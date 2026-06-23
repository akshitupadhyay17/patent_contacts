import scrapy


class PeopleProfileItem(scrapy.Item):
    name = scrapy.Field()
    job_role = scrapy.Field()
    email = scrapy.Field()
    phone_number = scrapy.Field()
    office = scrapy.Field()
    services_practice_areas = scrapy.Field()
    profile_url = scrapy.Field()
