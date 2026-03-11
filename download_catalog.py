"""Scrapes course catalog data from UChicago's college catalog website."""
from bs4 import BeautifulSoup
import pandas as pd
import requests
import re
import time

# scrape html from source
BASE_URL = "http://collegecatalog.uchicago.edu"
response = requests.get(BASE_URL + "/thecollege/programsofstudy/")
soup = BeautifulSoup(response.text, "html.parser")

# finds and scrapes list of departments and their urls from the home page
content = soup.find("div", id="content")
dept_container = content.find("p", class_="noindent")
department_list = []

for a in dept_container.find_all("a", href=True):
    href = a["href"]
    if not href.startswith("http"):
        href = f"http://collegecatalog.uchicago.edu{href}"
    department_list.append((a.get_text(strip=True), href))

# regex patterns
COURSE_NUM_PATTERN = r"[A-Z]{4}[\xa0]\d{5}"
COURSE_NAME_PATTERN = r"\.\s+(.+?)\.?\s+\d+[\s\xa0]+Units"
INSTRUCTOR_PATTERN = (
    r"Instructor\(s\):\s*(.+?)"
    r"(?=Terms Offered:|Prerequisite|Equivalent|Note|$)"
)
TERMS_PATTERN = (
    r"Terms Offered:\s*(.+?)"
    r"(?=Instructor|Note|Equivalent|$)"
)
QUARTERS_PATTERN = r"\b(Autumn|Winter|Spring|Summer)\b"
PREREQ_PATTERN = (
    r"Prerequisite\(s\):\s*(.+?)"
    r"(?=Instructor|Terms Offered:|Note|Equivalent|$)"
)
EQUIV_PATTERN = (
    r"Equivalent Course\(s\):\s*(.+?)"
    r"(?=Instructor|Terms Offered:|Note|Prerequisite|$)"
)

# initializes list to fill with scraped data
CATALOG_LIST = []

# finds courseblocks in each major's html
for dept_name, dept_url in department_list:
    dept_response = requests.get(dept_url)
    dept_soup = BeautifulSoup(dept_response.text, "html.parser")
    courses = dept_soup.find_all("div", class_="courseblock")

    # scrapes and processes data from each subclass, then adds to dataframe
    for block in courses:

        # was running into issues with missing data so added safeguards
        title_tag = block.find("p", class_="courseblocktitle")
        title = title_tag.get_text(strip=True) if title_tag else ""

        desc_tag = block.find("p", class_="courseblockdesc")
        desc = (desc_tag.get_text(strip=True).replace("\n", " ")
                if desc_tag else "")

        detail_tag = block.find("p", class_="courseblockdetail")
        detail = detail_tag.get_text(" ", strip=True) if detail_tag else ""

        # extract course number and name from title
        course_num = re.search(COURSE_NUM_PATTERN, title, re.DOTALL)
        if course_num:
            course_num = course_num.group(0).replace("\xa0", " ").strip()
        else:
            course_num = None

        course_name = re.search(COURSE_NAME_PATTERN, title)
        course_name = course_name.group(1) if course_name else None

        instructor = re.search(INSTRUCTOR_PATTERN, detail, re.DOTALL)
        instructor = instructor.group(1).strip() if instructor else None

        terms = re.search(TERMS_PATTERN, detail, re.DOTALL)
        terms_raw = terms.group(1).strip() if terms else None
        if terms_raw:
            quarters = re.findall(QUARTERS_PATTERN, terms_raw, re.I)
            terms = ", ".join(set(quarters)) if quarters else None
        else:
            terms = None

        prereq = re.search(PREREQ_PATTERN, detail, re.DOTALL)
        prereq = prereq.group(1).strip() if prereq else None

        equiv = re.search(EQUIV_PATTERN, detail, re.DOTALL)
        equiv = equiv.group(1).strip() if equiv else None

        CATALOG_LIST.append([
            dept_name, course_name, course_num, desc,
            terms, equiv, prereq, instructor
        ])

    # rate limiting
    time.sleep(3)

# saving to dataframe and csv
catalog = pd.DataFrame(
    CATALOG_LIST,
    columns=["Department", "Course Name", "Course Number",
             "Description", "Terms offered", "Equivalent courses",
             "Prerequisites", "Instructor(s)"]
)

catalog.to_csv("catalog.csv")
