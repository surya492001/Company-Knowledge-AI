
import json
import os
import xml.etree.ElementTree as ET

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)
from reportlab.lib.styles import getSampleStyleSheet

DATA_DIR = "data"

os.makedirs(DATA_DIR, exist_ok=True)


# ----------------------------------
# 1. CREATE EMPLOYEES.JSON
# ----------------------------------

employees = [
    {
        "employee_id": "EMP1001",
        "name": "Priya Sharma",
        "department": "IT",
        "designation": "IT Manager",
        "salary": 140000,
        "email": "priya@technova.com"
    },
    {
        "employee_id": "EMP1024",
        "name": "Rahul Nair",
        "department": "IT",
        "designation": "Software Engineer",
        "salary": 95000,
        "email": "rahul@technova.com"
    },
    {
        "employee_id": "EMP1025",
        "name": "Arjun Menon",
        "department": "IT",
        "designation": "Data Analyst",
        "salary": 85000,
        "email": "arjun@technova.com"
    },
    {
        "employee_id": "EMP2001",
        "name": "Ananya Rao",
        "department": "Finance",
        "designation": "Finance Manager",
        "salary": 125000,
        "email": "ananya@technova.com"
    },
    {
        "employee_id": "EMP2002",
        "name": "Meera Iyer",
        "department": "Finance",
        "designation": "Accountant",
        "salary": 75000,
        "email": "meera@technova.com"
    },
    {
        "employee_id": "EMP3001",
        "name": "Karan Mehta",
        "department": "HR",
        "designation": "HR Manager",
        "salary": 110000,
        "email": "karan@technova.com"
    }
]

with open(
    f"{DATA_DIR}/employees.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(employees, file, indent=4)

print("Created employees.json")


# ----------------------------------
# 2. CREATE EXPENSES.JSON
# ----------------------------------

expenses = [
    {
        "expense_id": "EXP001",
        "department": "IT",
        "year": 2025,
        "category": "Cloud Infrastructure",
        "amount": 1200000
    },
    {
        "expense_id": "EXP002",
        "department": "IT",
        "year": 2025,
        "category": "Software Licenses",
        "amount": 350000
    },
    {
        "expense_id": "EXP003",
        "department": "IT",
        "year": 2025,
        "category": "Hardware",
        "amount": 250000
    },
    {
        "expense_id": "EXP004",
        "department": "Finance",
        "year": 2025,
        "category": "Accounting Software",
        "amount": 150000
    },
    {
        "expense_id": "EXP005",
        "department": "HR",
        "year": 2025,
        "category": "Recruitment",
        "amount": 100000
    }
]

with open(
    f"{DATA_DIR}/expenses.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(expenses, file, indent=4)

print("Created expenses.json")


# ----------------------------------
# 3. CREATE DEPARTMENTS.XML
# ----------------------------------

root = ET.Element("company")

departments = [
    ("IT", "Priya Sharma", "EMP1001"),
    ("Finance", "Ananya Rao", "EMP2001"),
    ("HR", "Karan Mehta", "EMP3001")
]

for name, manager, manager_id in departments:

    department = ET.SubElement(
        root, "department"
    )

    ET.SubElement(
        department, "name"
    ).text = name

    ET.SubElement(
        department, "manager"
    ).text = manager

    ET.SubElement(
        department, "manager_id"
    ).text = manager_id


tree = ET.ElementTree(root)

tree.write(
    f"{DATA_DIR}/departments.xml",
    encoding="utf-8",
    xml_declaration=True
)

print("Created departments.xml")


# ----------------------------------
# 4. CREATE COMPANY POLICY PDF
# ----------------------------------

pdf_path = f"{DATA_DIR}/company_leave_policy.pdf"

doc = SimpleDocTemplate(
    pdf_path,
    pagesize=A4
)

styles = getSampleStyleSheet()

content = []

content.append(
    Paragraph(
        "TechNova Solutions - Leave Policy",
        styles["Title"]
    )
)

content.append(Spacer(1, 20))

policy_text = [
    "<b>1. Annual Leave</b>",
    "Every full-time employee is entitled to "
    "20 days of annual paid leave per calendar year.",

    "<b>2. Sick Leave</b>",
    "Employees are entitled to 10 days of paid sick "
    "leave per calendar year.",

    "<b>3. Leave Approval</b>",
    "Employees must submit leave requests to their "
    "reporting manager for approval.",

    "<b>4. Public Holidays</b>",
    "Employees are entitled to company-recognised "
    "public holidays.",

    "<b>5. Carry Forward</b>",
    "A maximum of 5 unused annual leave days may be "
    "carried forward to the following calendar year."
]

for paragraph in policy_text:

    content.append(
        Paragraph(paragraph, styles["BodyText"])
    )

    content.append(Spacer(1, 15))


doc.build(content)

print("Created company_leave_policy.pdf")


print("\nAll sample files generated successfully!")
