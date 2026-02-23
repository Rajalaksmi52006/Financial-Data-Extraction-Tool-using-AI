from datetime import datetime
import streamlit as st
import re
import os
import tempfile
import pandas as pd
import matplotlib.pyplot as plt
from transformers import pipeline
from PyPDF2 import PdfReader
import docx
from fpdf import FPDF
from io import BytesIO

@st.cache_resource
def load_ner():
    return pipeline("ner", model="dslim/bert-base-NER")

ner_pipeline = load_ner()

def extract_text_from_file(uploaded_file):
    """Extracts text from TXT, PDF, DOCX files"""
    if uploaded_file is None:
        return ""

    # Save uploaded file to temporary location
    with tempfile.NamedTemporaryFile(delete=False, suffix=uploaded_file.name) as tmp_file:
        tmp_file.write(uploaded_file.getvalue())
        tmp_path = tmp_file.name

    try:
        ext = uploaded_file.name.split(".")[-1].lower()
        text = ""

        if ext == "txt":
            with open(tmp_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()

        elif ext == "pdf":
            reader = PdfReader(tmp_path)
            for page in reader.pages:
                text += page.extract_text() + "\n"

        elif ext == "docx":
            doc = docx.Document(tmp_path)
            for para in doc.paragraphs:
                text += para.text + "\n"

        return text.strip()
    except Exception as e:
        st.error(f"Error extracting text: {str(e)}")
        return ""
    finally:
        # Clean up temporary file
        try:
            os.unlink(tmp_path)
        except:
            pass

def convert_indian_number(number_str, unit):
    """
    Convert Indian numbering system (lakhs, crores) to numeric value
    """
    try:
        # Remove commas and convert to float
        num = float(number_str.replace(",", ""))
        
        if unit.lower() in ['lakh', 'lakhs']:
            return num * 100000
        elif unit.lower() in ['crore', 'crores']:
            return num * 10000000
        elif unit.lower() in ['thousand', 'thousands']:
            return num * 1000
        else:
            return num
    except:
        return None

def format_large_numbers(value):
    """Format large numbers with Cr for Crores and L for Lakhs"""
    if value == "Not found" or value is None:
        return value
    
    try:
        num = float(value)
        if num >= 10000000:  # Crores
            return f"{num/10000000:.1f}Cr"
        elif num >= 100000:  # Lakhs
            return f"{num/100000:.1f}L"
        else:
            return f"{num:,.0f}"
    except:
        return value

def extract_financial_data(text):
    """Extract financial data using multiple techniques"""
    data = {
        "Company Name": "Not found",
        "Revenue": "Not found",
        "Profit": "Not found",
        "Expenses": "Not found",
        "Tax": "Not found",
        "Assets": "Not found",
        "Liabilities": "Not found",
        "Cash Flow": "Not found",
        "Financial Year": "Not found",
        "Net Worth": "Not found",
        "Current Ratio": "Not found",
        "Debt to Equity": "Not found",
        "Return on Equity": "Not found",
        "Operating Income": "Not found"
    }
    
    # Try to extract company name using NER
    try:
        company = extract_with_hf(text)
        if company != "Not found":
            data["Company Name"] = company
    except:
        pass
    
    # Try to find financial year
    year_patterns = [
        r"Financial Year[\s:\-]+(\d{4})",
        r"Fiscal Year[\s:\-]+(\d{4})",
        r"Year[\s:\-]+(\d{4})",
        r"FY[\s:\-]+(\d{4})",
        r"\b(20\d{2})\b"
    ]
    
    for pattern in year_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            data["Financial Year"] = match.group(1)
            break
    
    # Updated regex patterns for Indian Rupees with lakhs and crores support
    patterns = {
        "Revenue": [
            r"Revenue[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Total Revenue[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Sales[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Total Income[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Revenue.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Sales.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Revenue.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Sales.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
        ],
        "Profit": [
            r"Net Profit[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Profit[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Net Income[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|th thousand|thousands)?",
            r"Net Earnings[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Profit.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Net Income.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Profit.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Net Income.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
        ],
        "Expenses": [
            r"Total Expenses[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Expenses[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Operating Expenses[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Total Costs[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Expenses.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Cost.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Expenses.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Cost.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
        ],
        "Tax": [
            r"Income Tax[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Tax Expense[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Tax[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Taxation[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Tax.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Tax.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
        ],
        "Assets": [
            r"Total Assets[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Assets[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Current Assets[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Fixed Assets[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Assets.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Assets.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
        ],
        "Liabilities": [
            r"Total Liabilities[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Liabilities[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Current Liabilities[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Long-term Liabilities[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Liabilities.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Liabilities.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
        ],
        "Cash Flow": [
            r"Cash Flow[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Operating Cash Flow[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Net Cash Flow[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Cash from Operations[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Cash Flow.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Cash Flow.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
        ],
        "Net Worth": [
            r"Net Worth[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Shareholders' Equity[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Equity[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Net Worth.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Net Worth.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
        ],
        "Operating Income": [
            r"Operating Income[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Operating Profit[\s:\-]+(?:Rs\.|₹|INR)?\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Operating Income.*?(?:Rs\.|₹|INR)\s*([\d,]+(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?",
            r"Operating Income.*?(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
        ]
    }

    # Extract using patterns
    for field, pattern_list in patterns.items():
        all_values = []
        for pattern in pattern_list:
            try:
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    for match in matches:
                        # Handle different match formats
                        if isinstance(match, tuple):
                            number_part = match[0]
                            unit_part = match[1] if len(match) > 1 else ""
                        else:
                            number_part = match
                            unit_part = ""
                        
                        # Clean the match - remove commas and ensure it's a valid number
                        clean_match = number_part.replace(",", "").replace(" ", "").strip()
                        
                        if clean_match.replace(".", "").isdigit():
                            # Convert Indian numbering system if unit is specified
                            if unit_part:
                                converted_value = convert_indian_number(clean_match, unit_part)
                                if converted_value:
                                    all_values.append(converted_value)
                            else:
                                all_values.append(float(clean_match))
            except re.error as e:
                st.error(f"Regex error in pattern '{pattern}': {str(e)}")
                continue
            except Exception as e:
                st.error(f"Error processing match: {str(e)}")
                continue
        
        if all_values:
            # For financial values, take the largest number (usually the total)
            data[field] = str(max(all_values))
    
    # Fallback: Look for numbers near financial keywords
    financial_terms = {
        "Revenue": ["revenue", "sales", "income"],
        "Profit": ["profit", "net income", "earnings"],
        "Expenses": ["expenses", "costs", "operating expenses"],
        "Tax": ["tax", "income tax", "taxation"],
        "Assets": ["assets", "total assets", "current assets"],
        "Liabilities": ["liabilities", "debt", "total liabilities"],
        "Cash Flow": ["cash flow", "operating cash flow"],
        "Net Worth": ["net worth", "shareholders equity", "equity"],
        "Operating Income": ["operating income", "operating profit"]
    }
    
    for field, terms in financial_terms.items():
        if data[field] == "Not found":
            for term in terms:
                # Look for numbers near the term with Indian units
                pattern = fr"{term}[\s\S]{{0,200}}?(\d{{1,3}}(?:,\d{{3}})*\.?\d{{0,2}})\s*(lakh|lakhs|crore|crores|thousand|thousands)?"
                try:
                    matches = re.findall(pattern, text, re.IGNORECASE)
                    if matches:
                        # Take the largest number found near the term
                        numbers = []
                        for match in matches:
                            if isinstance(match, tuple):
                                number_part = match[0]
                                unit_part = match[1] if len(match) > 1 else ""
                            else:
                                number_part = match
                                unit_part = ""
                            
                            clean_match = number_part.replace(",", "").replace(" ", "").strip()
                            if clean_match.replace(".", "").isdigit():
                                # Convert Indian numbering system if unit is specified
                                if unit_part:
                                    converted_value = convert_indian_number(clean_match, unit_part)
                                    if converted_value:
                                        numbers.append(converted_value)
                                else:
                                    numbers.append(float(clean_match))
                        
                        if numbers:
                            data[field] = str(max(numbers))
                        break
                except re.error as e:
                    st.error(f"Regex error in fallback pattern '{pattern}': {str(e)}")
                    continue
    
    # Calculate ratios if we have the necessary data
    try:
        assets = float(data["Assets"]) if data["Assets"] != "Not found" else None
        liabilities = float(data["Liabilities"]) if data["Liabilities"] != "Not found" else None
        profit = float(data["Profit"]) if data["Profit"] != "Not found" else None
        equity = float(data["Net Worth"]) if data["Net Worth"] != "Not found" else None
        
        # Current Ratio (Assets / Liabilities)
        if assets and liabilities and liabilities > 0:
            data["Current Ratio"] = f"{assets / liabilities:.2f}"
        
        # Debt to Equity (Liabilities / Equity)
        if liabilities and equity and equity > 0:
            data["Debt to Equity"] = f"{liabilities / equity:.2f}"
        
        # Return on Equity (Profit / Equity)
        if profit and equity and equity > 0:
            data["Return on Equity"] = f"{(profit / equity) * 100:.2f}%"
            
    except:
        pass
    
    return data

def extract_with_hf(text):
    """Use Hugging Face NER for company name"""
    try:
        result = ner_pipeline(text)
        company_parts = []
        for r in result:
            if r['entity'] in ['B-ORG', 'I-ORG']:
                company_parts.append(r['word'].replace("##", ""))
        
        if company_parts:
            return " ".join(company_parts)
        return "Not found"
    except:
        return "Not found"

def clean_numeric(value):
    if value == "Not found":
        return None
    try:
        # Handle percentage values for Return on Equity
        if "%" in str(value):
            return float(value.replace("%", ""))
        return float(value)
    except:
        return None

def format_currency(value, currency="₹"):
    """Format numeric values as currency with proper formatting"""
    if value == "Not found" or value is None:
        return value
    try:
        # Handle string values with commas
        if isinstance(value, str):
            value = value.replace(",", "")
        num_value = float(value)
        return f"{currency}{num_value:,.2f}"
    except:
        return value

def get_health_status(value, metric):
    """Determine health status for financial metrics"""
    if value == "Not found" or value is None:
        return "❓ Unknown"
    
    try:
        # Handle percentage values for Return on Equity and Return on Assets
        if metric in ["Return on Equity", "Return on Assets"] and "%" in str(value):
            num_value = float(value.replace("%", ""))
        else:
            num_value = float(value)
        
        if metric in ["Current Ratio"]:
            if num_value > 2.0:
                return "✅ Good"
            elif num_value > 1.0:
                return "⚠️ Average"
            else:
                return "❌ Poor"
                
        elif metric in ["Debt to Equity"]:
            if num_value < 0.5:
                return "✅ Good"
            elif num_value < 1.0:
                return "⚠️ Average"
            else:
                return "❌ Poor"
                
        elif metric in ["Return on Equity", "Return on Assets"]:
            if num_value > 15:
                return "✅ Good"
            elif num_value > 8:
                return "⚠️ Average"
            else:
                return "❌ Poor"
                
        elif metric in ["Profit Margin"]:
            if num_value > 20:
                return "✅ Good"
            elif num_value > 10:
                return "⚠️ Average"
            else:
                return "❌ Poor"
                
    except:
        return "❓ Unknown"
    
    return "❓ Unknown"

def create_pdf_report(all_docs_data):
    """Create a PDF report from all extracted data"""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    
    # Use standard font without Unicode
    pdf.set_font("Arial", size=12)
    
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Financial Data Extraction Report", 0, 1, "C")
    pdf.ln(10)
    
    pdf.set_font("Arial", "", 12)
    for i, doc_data in enumerate(all_docs_data):
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 10, f"Document {i+1}: {doc_data['Source']}", 0, 1)
        pdf.set_font("Arial", "", 12)
        
        # Add financial data with proper formatting
        fields_to_display = [
            "Company Name", "Financial Year", "Revenue", "Profit", "Expenses", 
            "Tax", "Assets", "Liabilities", "Cash Flow", "Net Worth",
            "Operating Income", "Current Ratio", "Debt to Equity", "Return on Equity"
        ]
        
        for field in fields_to_display:
            value = doc_data.get(field, "Not found")
            
            # Format currency values (use "Rs." instead of rupee symbol to avoid encoding issues)
            if value != "Not found" and field in ["Revenue", "Profit", "Expenses", "Tax", 
                                                "Assets", "Liabilities", "Cash Flow", 
                                                "Net Worth", "Operating Income"]:
                try:
                    value = f"Rs. {float(value):,.2f}"
                except (ValueError, TypeError):
                    pass
            
            pdf.cell(0, 8, f"{field}: {value}", 0, 1)
        
        pdf.ln(10)
    
    # Return PDF as bytes with Latin-1 encoding
    return pdf.output(dest='S').encode('latin-1', 'replace')

def create_single_pdf_report(doc_data):
    """Create a PDF report for a single document"""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    
    # Use standard font without Unicode
    pdf.set_font("Arial", size=12)
    
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Financial Data Extraction Report", 0, 1, "C")
    pdf.ln(10)
    
    pdf.set_font("Arial", "B", 14)
    pdf.cell(0, 10, f"Document: {doc_data['Source']}", 0, 1)
    pdf.set_font("Arial", "", 12)
    
    # Add financial data with proper formatting
    fields_to_display = [
        "Company Name", "Financial Year", "Revenue", "Profit", "Expenses", 
        "Tax", "Assets", "Liabilities", "Cash Flow", "Net Worth",
        "Operating Income", "Current Ratio", "Debt to Equity", "Return on Equity"
    ]
    
    for field in fields_to_display:
        value = doc_data.get(field, "Not found")
        
        # Format currency values (use "Rs." instead of rupee symbol to avoid encoding issues)
        if value != "Not found" and field in ["Revenue", "Profit", "Expenses", "Tax", 
                                            "Assets", "Liabilities", "Cash Flow", 
                                            "Net Worth", "Operating Income"]:
            try:
                value = f"Rs. {float(value):,.2f}"
            except (ValueError, TypeError):
                pass
        
        pdf.cell(0, 8, f"{field}: {value}", 0, 1)
    
    # Return PDF as bytes with Latin-1 encoding
    return pdf.output(dest='S').encode('latin-1', 'replace')

def create_charts_pdf(all_docs_data):
    """Create a PDF with all charts"""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    
    # Add a title page
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Financial Charts Report", 0, 1, "C")
    pdf.ln(10)
    pdf.set_font("Arial", "", 12)
    pdf.cell(0, 10, f"Report generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 0, 1)
    pdf.ln(5)
    
    # Create temporary directory for charts
    with tempfile.TemporaryDirectory() as temp_dir:
        # Generate and save all charts
        chart_paths = []
        
        # Bar charts for each document
        for i, doc_data in enumerate(all_docs_data):
            bar_fig = create_comprehensive_bar_chart(doc_data, f"Financial Metrics - {doc_data.get('Company Name', f'Document {i+1}')}")
            if bar_fig:
                chart_path = os.path.join(temp_dir, f"bar_chart_{i}.png")
                bar_fig.savefig(chart_path, format="png", dpi=150, bbox_inches="tight")
                chart_paths.append(("Bar Chart", chart_path, f"Document {i+1}: {doc_data.get('Company Name', 'Unknown')}"))
                plt.close(bar_fig)
        
        # Pie charts for each document
        for i, doc_data in enumerate(all_docs_data):
            pie_fig = create_comprehensive_pie_chart(doc_data, f"Financial Distribution - {doc_data.get('Company Name', f'Document {i+1}')}", size=(8, 6))
            if pie_fig:
                chart_path = os.path.join(temp_dir, f"pie_chart_{i}.png")
                pie_fig.savefig(chart_path, format="png", dpi=150, bbox_inches="tight")
                chart_paths.append(("Pie Chart", chart_path, f"Document {i+1}: {doc_data.get('Company Name', 'Unknown')}"))
                plt.close(pie_fig)
        
        # Comparison charts if multiple documents
        if len(all_docs_data) > 1:
            metrics = ["Revenue", "Profit", "Operating Income", "Assets", "Liabilities", "Cash Flow", "Return on Equity"]
            for metric in metrics:
                comp_fig = create_comparison_chart(all_docs_data, metric, figsize=(10, 6))
                if comp_fig:
                    chart_path = os.path.join(temp_dir, f"comparison_{metric}.png")
                    comp_fig.savefig(chart_path, format="png", dpi=150, bbox_inches="tight")
                    chart_paths.append(("Comparison Chart", chart_path, f"{metric} Comparison"))
                    plt.close(comp_fig)
            
            # Trend chart
            trend_fig = create_trend_chart(all_docs_data)
            if trend_fig:
                chart_path = os.path.join(temp_dir, "trend_chart.png")
                trend_fig.savefig(chart_path, format="png", dpi=150, bbox_inches="tight")
                chart_paths.append(("Trend Chart", chart_path, "Financial Trends Over Years"))
                plt.close(trend_fig)
        
        # Add charts to PDF
        for chart_type, chart_path, title in chart_paths:
            pdf.add_page()
            pdf.set_font("Arial", "B", 14)
            pdf.cell(0, 10, title, 0, 1)
            pdf.ln(5)
            
            # Add chart image to PDF
            try:
                pdf.image(chart_path, x=10, y=30, w=190)
            except:
                pdf.cell(0, 10, "Chart could not be loaded", 0, 1)
    
    # Return PDF as bytes
    try:
        return pdf.output(dest='S').encode('utf-8')
    except:
        return pdf.output(dest='S').encode('latin-1', 'replace')

def calculate_financial_health(revenue, profit, expenses, assets, liabilities, net_worth=None):
    """Calculate financial health metrics including ROE"""
    metrics = {}
    
    try:
        # Convert string values to float, handling "Not found" and commas
        def safe_convert(value):
            if value == "Not found" or value is None:
                return None
            try:
                # Remove commas and any currency symbols
                clean_value = str(value).replace(",", "").replace("₹", "").replace("Rs.", "").strip()
                return float(clean_value)
            except:
                return None
        
        revenue_val = safe_convert(revenue)
        profit_val = safe_convert(profit)
        expenses_val = safe_convert(expenses)
        assets_val = safe_convert(assets)
        liabilities_val = safe_convert(liabilities)
        net_worth_val = safe_convert(net_worth) if net_worth else None
        
        # Profit margin
        if revenue_val and profit_val and revenue_val > 0:
            profit_margin = (profit_val / revenue_val) * 100
            metrics["Profit Margin"] = f"{profit_margin:.2f}%"
            metrics["Profit Margin Status"] = get_health_status(profit_margin, "Profit Margin")
        else:
            metrics["Profit Margin"] = "N/A"
            metrics["Profit Margin Status"] = "❓ Unknown"
            
        # Expense ratio
        if revenue_val and expenses_val and revenue_val > 0:
            expense_ratio = (expenses_val / revenue_val) * 100
            metrics["Expense Ratio"] = f"{expense_ratio:.2f}%"
        else:
            metrics["Expense Ratio"] = "N/A"
            
        # Return on Assets
        if profit_val and assets_val and assets_val > 0:
            return_on_assets = (profit_val / assets_val) * 100
            metrics["Return on Assets"] = f"{return_on_assets:.2f}%"
            metrics["ROA Status"] = get_health_status(return_on_assets, "Return on Assets")
        else:
            metrics["Return on Assets"] = "N/A"
            metrics["ROA Status"] = "❓ Unknown"
            
        # Debt to Assets ratio
        if liabilities_val and assets_val and assets_val > 0:
            debt_to_assets = (liabilities_val / assets_val) * 100
            metrics["Debt to Assets"] = f"{debt_to_assets:.2f}%"
        else:
            metrics["Debt to Assets"] = "N/A"
            
        # Return on Equity (if net worth is available)
        if profit_val and net_worth_val and net_worth_val > 0:
            return_on_equity = (profit_val / net_worth_val) * 100
            metrics["Return on Equity"] = f"{return_on_equity:.2f}%"
            metrics["ROE Status"] = get_health_status(return_on_equity, "Return on Equity")
        else:
            metrics["Return on Equity"] = "N/A"
            metrics["ROE Status"] = "❓ Unknown"
            
    except Exception as e:
        # Add debug information
        metrics["Error"] = f"Calculation error: {str(e)}"
        metrics["Profit Margin"] = "N/A"
        metrics["Profit Margin Status"] = "❓ Unknown"
        metrics["Expense Ratio"] = "N/A"
        metrics["Return on Assets"] = "N/A"
        metrics["ROA Status"] = "❓ Unknown"
        metrics["Debt to Assets"] = "N/A"
        metrics["Return on Equity"] = "N/A"
        metrics["ROE Status"] = "❓ Unknown"
        
    return metrics

def create_comprehensive_bar_chart(doc_data, title):
    """Create a bar chart with all financial metrics"""
    # Focus on important financial metrics
    financial_fields = ["Revenue", "Profit", "Operating Income", "Assets", "Liabilities", "Net Worth"]
    values = []
    labels = []
    
    for field in financial_fields:
        value = doc_data.get(field, "Not found")
        if value != "Not found":
            try:
                values.append(float(value))
                labels.append(field)
            except:
                pass
    
    if values:
        fig, ax = plt.subplots(figsize=(12, 8))
        colors = ['#4CAF50', '#2196F3', '#FF9800', '#F44336', '#9C27B0', '#607D8B', '#795548']
        bars = ax.bar(labels, values, color=colors[:len(values)])
        ax.set_title(title, fontweight='bold', fontsize=16)
        ax.set_ylabel('Amount (₹)', fontweight='bold')
        
        # Add value labels on bars
        for bar, value in zip(bars, values):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + 0.05,
                    f'₹{value:,.2f}', ha='center', va='bottom', fontweight='bold')
        
        plt.xticks(rotation=45)
        plt.tight_layout()
        return fig
    return None

def create_comprehensive_pie_chart(doc_data, title, size=(10, 8)):
    """Create a pie chart with all financial metrics"""
    # Focus on important financial metrics
    financial_fields = ["Revenue", "Profit", "Operating Income", "Assets", "Liabilities", "Net Worth"]
    values = []
    labels = []
    
    for field in financial_fields:
        value = doc_data.get(field, "Not found")
        if value != "Not found":
            try:
                values.append(float(value))
                labels.append(field)
            except:
                pass
    
    if values:
        colors = ['#4CAF50', '#2196F3', '#FF9800', '#F44336', '#9C27B0', '#607D8B', '#795548']
        fig, ax = plt.subplots(figsize=size)
        
        # Create pie chart with improved formatting
        wedges, texts, autotexts = ax.pie(
            values, 
            labels=labels, 
            autopct=lambda pct: f'{pct:.1f}%',
            startangle=90, 
            colors=colors[:len(values)],
            textprops={'fontsize': 10, 'fontweight': 'bold'}  # Smaller font size
        )
        
        ax.set_aspect('equal')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        
        # Add a legend with values
        legend_labels = [f'{label}: ₹{value:,.2f}' for label, value in zip(labels, values)]
        ax.legend(wedges, legend_labels, title="Financial Metrics", loc="center left", 
                 bbox_to_anchor=(1, 0, 0.5, 1), fontsize=9)  # Smaller font size in legend
        
        # Make autopct text bold and larger
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
            autotext.set_fontsize(9)  # Smaller font size
        
        plt.tight_layout()
        return fig
    return None

def create_comparison_chart(all_docs_data, metric, figsize=(10, 6)):
    """Create a bar chart comparing a specific metric across documents"""
    companies = []
    values = []
    
    for doc in all_docs_data:
        value = doc.get(metric, "Not found")
        if value != "Not found":
            try:
                # Handle percentage values for Return on Equity
                if metric == "Return on Equity" and "%" in value:
                    values.append(float(value.replace("%", "")))
                else:
                    values.append(float(value))
                companies.append(doc.get("Company Name", "Unknown"))
            except:
                pass
    
    if values and len(values) > 1:
        fig, ax = plt.subplots(figsize=figsize)
        colors = ['#4CAF50', '#2196F3', '#FF9800', '#F44336', '#9C27B0']
        bars = ax.bar(companies, values, color=colors[:len(companies)])
        ax.set_title(f'{metric} Comparison', fontweight='bold', fontsize=16)
        
        # Set appropriate y-axis label
        if metric == "Return on Equity":
            ax.set_ylabel('Percentage (%)', fontweight='bold')
        else:
            ax.set_ylabel('Amount (₹)', fontweight='bold')
        
        # Add value labels on bars
        for bar, value in zip(bars, values):
            height = bar.get_height()
            if metric == "Return on Equity":
                ax.text(bar.get_x() + bar.get_width()/2., height + 0.05,
                        f'{value:.2f}%', ha='center', va='bottom', fontweight='bold')
            else:
                ax.text(bar.get_x() + bar.get_width()/2., height + 0.05,
                        f'₹{value:,.2f}', ha='center', va='bottom', fontweight='bold')
        
        plt.xticks(rotation=45)
        plt.tight_layout()
        return fig
    return None

def create_trend_chart(all_docs_data):
    """Create a line chart showing trends if financial year info is available"""
    # Group by financial year if available
    yearly_data = {}
    
    for doc in all_docs_data:
        year = doc.get("Financial Year", "Unknown")
        if year != "Not found" and year != "Unknown":
            if year not in yearly_data:
                yearly_data[year] = []
            yearly_data[year].append(doc)
    
    # Check if we have enough data to create a trend chart
    if len(yearly_data) <= 1:
        return None
    
    # We have multiple years, create trend chart
    years = sorted(yearly_data.keys())
    metrics = ["Revenue", "Profit", "Assets"]
    
    fig, ax = plt.subplots(figsize=(12, 8))
    
    for metric in metrics:
        values = []
        for year in years:
            year_docs = yearly_data[year]
            # Calculate average for the year
            total = 0
            count = 0
            for doc in year_docs:
                value = doc.get(metric, "Not found")
                if value != "Not found":
                    try:
                        total += float(value)
                        count += 1
                    except:
                        pass
            if count > 0:
                values.append(total / count)
            else:
                values.append(0)
        
        ax.plot(years, values, marker='o', label=metric, linewidth=3, markersize=8)

    ax.set_xlabel('Financial Year', fontweight='bold')
    ax.set_ylabel('Amount (₹)', fontweight='bold')
    ax.set_title('Financial Trends Over Years', fontweight='bold', fontsize=16)
    ax.legend()
    ax.grid(True, linestyle='--', alpha=0.7)
    plt.xticks(rotation=45)
    plt.tight_layout()
    return fig

def create_health_indicators(doc_data):
    """Create visual health indicators for key metrics"""
    metrics = [
        ("Current Ratio", doc_data.get("Current Ratio", "Not found")),
        ("Debt to Equity", doc_data.get("Debt to Equity", "Not found")),
        ("Return on Equity", doc_data.get("Return on Equity", "Not found"))
    ]
    
    health_data = []
    for metric, value in metrics:
        status = get_health_status(value, metric)
        health_data.append({
            "Metric": metric,
            "Value": value,
            "Status": status
        })
    
    return health_data

# -------------------- Enhanced Chatbot Functions --------------------
def get_chatbot_response(user_input, all_docs_data):
    """Enhanced chatbot response function with improved analysis"""
    user_input = user_input.lower().strip()
    
    # Check for specific financial metrics
    financial_terms = {
        'revenue': ['revenue', 'sales', 'income'],
        'profit': ['profit', 'net income', 'earnings', 'bottom line'],
        'expenses': ['expenses', 'costs', 'expenditure', 'spending'],
        'assets': ['assets', 'property', 'equipment', 'inventory'],
        'liabilities': ['liabilities', 'debt', 'loan', 'obligation'],
        'cash flow': ['cash flow', 'cashflow', 'liquidity'],
        'tax': ['tax', 'taxation', 'income tax'],
        'ratio': ['ratio', 'current ratio', 'debt to equity', 'return on equity'],
        'health': ['health', 'performance', 'how is', 'status'],
        'comparison': ['compare', 'comparison', 'versus', 'vs', 'difference', 'better', 'worse'],
        'trend': ['trend', 'over time', 'history', 'progress'],
        'recommendation': ['recommend', 'suggestion', 'advice', 'should i', 'what to do']
    }
    
    response = ""
    
    # Check for greeting
    if any(word in user_input for word in ['hello', 'hi', 'hey', 'greetings']):
        return "Hello! I'm your financial assistant. I can help you analyze financial data from the extracted documents. What would you like to know?"
    
    # Check for help request
    if any(word in user_input for word in ['help', 'what can you do', 'support', 'assist']):
        return "I can answer questions about financial metrics like revenue, profit, expenses, assets, liabilities, cash flow. I can also provide health assessments of financial ratios, compare data across multiple documents, analyze trends, and provide recommendations."
    
    # Check for thanks
    if any(word in user_input for word in ['thank', 'thanks', 'appreciate']):
        return "You're welcome! Is there anything else you'd like to know about the financial data?"
    
    # Check for health/performance questions
    if any(word in user_input for word in ['health', 'performance', 'how is', 'status']):
        response = "Here's the financial health assessment:\n\n"
        
        for i, doc in enumerate(all_docs_data):
            company = doc.get("Company Name", f"Document {i+1}")
            response += f"**{company}**:\n"
            
            # Get health indicators
            health_data = create_health_indicators(doc)
            for item in health_data:
                response += f"  - {item['Metric']}: {item['Value']} {item['Status']}\n"
            
            # Add profit margin if available
            revenue = doc.get("Revenue", "Not found")
            profit = doc.get("Profit", "Not found")
            if revenue != "Not found" and profit != "Not found":
                try:
                    profit_margin = (float(profit) / float(revenue)) * 100
                    status = get_health_status(profit_margin, "Profit Margin")
                    response += f"  - Profit Margin: {profit_margin:.2f}% {status}\n"
                except:
                    pass
            
            response += "\n"
        
        return response
    
    # Check for comparison requests
    if any(word in user_input for word in ['compare', 'comparison', 'versus', 'vs', 'difference', 'better', 'worse']):
        # Find which metrics to compare
        metrics_to_compare = []
        for metric in financial_terms.keys():
            if any(keyword in user_input for keyword in financial_terms[metric]):
                metrics_to_compare.append(metric)
        
        if metrics_to_compare:
            response = "Here's the comparison you requested:\n\n"
            
            for metric in metrics_to_compare:
                response += f"**{metric.title()}**:\n"
                values = []
                companies = []
                
                for i, doc in enumerate(all_docs_data):
                    value = doc.get(metric.title(), "Not found")
                    company = doc.get("Company Name", f"Document {i+1}")
                    
                    if value != "Not found":
                        try:
                            if metric == 'ratio' and 'return on equity' in metric:
                                formatted_value = f"{float(value.replace('%', '')):.2f}%"
                            else:
                                formatted_value = format_large_numbers(value)
                            response += f"  - {company}: {formatted_value}\n"
                            values.append(float(value.replace('%', '') if '%' in value else float(value)))
                            companies.append(company)
                        except:
                            response += f"  - {company}: {value}\n"
                    else:
                        response += f"  - {company}: No data available\n"
                
                # Add analysis of comparison
                if values:
                    max_val = max(values)
                    min_val = min(values)
                    max_company = companies[values.index(max_val)]
                    min_company = companies[values.index(min_val)]
                    
                    if metric == 'ratio' and 'return on equity' in metric:
                        response += f"\n  **Analysis**: {max_company} has the highest {metric} ({max_val:.2f}%), while {min_company} has the lowest ({min_val:.2f}%).\n"
                    else:
                        response += f"\n  **Analysis**: {max_company} has the highest {metric} (₹{max_val:,.2f}), while {min_company} has the lowest (₹{min_val:,.2f}).\n"
                
                response += "\n"
            
            return response
        else:
            # General comparison
            response = "Here's a general comparison of all companies:\n\n"
            
            for i, doc in enumerate(all_docs_data):
                company = doc.get("Company Name", f"Document {i+1}")
                response += f"**{company}**:\n"
                
                for field in ["Revenue", "Profit", "Assets", "Liabilities", "Net Worth"]:
                    value = doc.get(field, "Not found")
                    if value != "Not found":
                        try:
                            formatted_value = format_large_numbers(value)
                            response += f"  - {field}: {formatted_value}\n"
                        except:
                            response += f"  - {field}: {value}\n"
                
                response += "\n"
            
            return response
    
    # Check for trend analysis
    if any(word in user_input for word in ['trend', 'over time', 'history', 'progress']):
        # Group by financial year if available
        yearly_data = {}
        
        for doc in all_docs_data:
            year = doc.get("Financial Year", "Unknown")
            if year != "Not found" and year != "Unknown":
                if year not in yearly_data:
                    yearly_data[year] = []
                yearly_data[year].append(doc)
        
        if len(yearly_data) > 1:
            response = "Here's the trend analysis over years:\n\n"
            years = sorted(yearly_data.keys())
            
            for year in years:
                response += f"**Year {year}**:\n"
                year_docs = yearly_data[year]
                
                # Calculate averages for the year
                metrics = ["Revenue", "Profit", "Assets"]
                for metric in metrics:
                    total = 0
                    count = 0
                    for doc in year_docs:
                        value = doc.get(metric, "Not found")
                        if value != "Not found":
                            try:
                                total += float(value)
                                count += 1
                            except:
                                pass
                    
                    if count > 0:
                        avg_value = total / count
                        response += f"  - Average {metric}: ₹{avg_value:,.2f}\n"
                
                response += "\n"
            
            return response
        else:
            return "I don't have enough yearly data to show trends. Please ensure documents have financial year information."
    
    # Check for recommendation requests
    if any(word in user_input for word in ['recommend', 'suggestion', 'advice', 'should i', 'what to do']):
        response = "Based on the financial data, here are my recommendations:\n\n"
        
        for i, doc in enumerate(all_docs_data):
            company = doc.get("Company Name", f"Document {i+1}")
            response += f"**{company}**:\n"
            
            # Analyze financial health
            health_data = create_health_indicators(doc)
            
            for item in health_data:
                if "Poor" in item['Status']:
                    if item['Metric'] == "Current Ratio":
                        response += f"  - ⚠️ Improve liquidity by reducing short-term liabilities or increasing current assets. Current ratio is {item['Value']} (should be > 1.0)\n"
                    elif item['Metric'] == "Debt to Equity":
                        response += f"  - ⚠️ Reduce debt levels. Debt to equity ratio is {item['Value']} (should be < 1.0)\n"
                    elif item['Metric'] == "Return on Equity":
                        response += f"  - ⚠️ Improve profitability. ROE is {item['Value']} (should be > 8%)\n"
            
            # Check profit margin
            revenue = doc.get("Revenue", "Not found")
            profit = doc.get("Profit", "Not found")
            if revenue != "Not found" and profit != "Not found":
                try:
                    profit_margin = (float(profit) / float(revenue)) * 100
                    if profit_margin < 10:
                        response += f"  - ⚠️ Improve profit margins. Current margin is {profit_margin:.2f}% (should be > 10%)\n"
                except:
                    pass
            
            # Add positive feedback for good metrics
            good_count = sum(1 for item in health_data if "Good" in item['Status'])
            if good_count == len(health_data):
                response += "  - ✅ Excellent financial health across all metrics!\n"
            
            response += "\n"
        
        response += "**General Recommendations**:\n"
        response += "  - 📈 Focus on increasing revenue while controlling expenses\n"
        response += "  - 💰 Maintain a healthy cash flow for operational needs\n"
        response += "  - 📊 Regularly monitor key financial ratios\n"
        response += "  - 🔍 Conduct thorough financial analysis before major decisions\n"
        
        return response
    
    # Check for specific metric queries
    for metric, keywords in financial_terms.items():
        if any(keyword in user_input for keyword in keywords):
            response += f"Here's the information about {metric}:\n\n"
            
            for i, doc in enumerate(all_docs_data):
                value = doc.get(metric.title(), "Not found")
                company = doc.get("Company Name", f"Document {i+1}")
                
                if value != "Not found":
                    try:
                        if metric == 'ratio' and 'return on equity' in metric:
                            formatted_value = f"{float(value.replace('%', '')):.2f}%"
                        else:
                            formatted_value = format_large_numbers(value)
                        response += f"**{company}**: {formatted_value}\n"
                    except:
                        response += f"**{company}**: {value}\n"
                else:
                    response += f"**{company}**: No data available\n"
            
            # Add analysis for ratios
            if metric == 'ratio':
                response += "\n**Ratio Analysis**:\n"
                response += "- Current Ratio > 2.0: ✅ Good (Strong short-term liquidity)\n"
                response += "- Current Ratio 1.0-2.0: ⚠️ Average (Adequate liquidity)\n"
                response += "- Current Ratio < 1.0: ❌ Poor (Potential liquidity issues)\n\n"
                response += "- Debt to Equity < 0.5: ✅ Good (Low leverage)\n"
                response += "- Debt to Equity 0.5-1.0: ⚠️ Average (Moderate leverage)\n"
                response += "- Debt to Equity > 1.0: ❌ Poor (High leverage)\n\n"
                response += "- Return on Equity > 15%: ✅ Good (Strong profitability)\n"
                response += "- Return on Equity 8-15%: ⚠️ Average (Moderate profitability)\n"
                response += "- Return on Equity < 8%: ❌ Poor (Weak profitability)\n"
            return response
    
    # Default response if no specific financial term is detected
    return "I can help you analyze financial data. You can ask me about revenue, profit, expenses, assets, liabilities, cash flow, financial health, comparisons between companies, trends over time, or recommendations. If you want to compare documents, just ask!"

# -------------------- Streamlit App Configuration --------------------
st.set_page_config(
    page_title="Financial Data Extractor",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)
# Add custom CSS for table styling
st.markdown("""
<style>
.custom-table {
    border: 2px solid black !important;
    border-collapse: collapse !important;
    width: 100% !important;
}
.custom-table th, .custom-table td {
    border: 2px solid black !important;
    font-weight: bold !important;
    padding: 8px !important;
    text-align: center !important;
}
.custom-table th {
    background-color: #f2f2f2 !important;
    color: red !important;
}
.custom-table td:nth-child(1), /* Field column */
.custom-table td:nth-child(2) { /* Value column */
    color: black !important;
}
</style>
""", unsafe_allow_html=True)

# Initialize session state
if "all_docs_data" not in st.session_state:
    st.session_state.all_docs_data = []
if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar
st.sidebar.header("⚙️ System Tools")
if st.sidebar.button("🗑️ Clean Up All Data", use_container_width=True):
    # Clear session state
    st.session_state.all_docs_data = []
    st.session_state.messages = []
    st.success("✅ All data cleaned up successfully!")
    st.rerun()

# Instructions for better extraction
st.sidebar.header("💡 Tips for Better Extraction")
st.sidebar.info("""
- Use clear financial statements with labeled fields
- Ensure documents contain terms like 'Revenue', 'Profit', 'Assets', etc.
- For best results, use documents with consistent formatting
- PDFs with selectable text work better than scanned documents
""")

# Add debug option to see extracted text
if st.sidebar.checkbox("🔍 Show Debug Information"):
    if st.session_state.all_docs_data:
        st.sidebar.write("### Extracted Text Preview")
        for i, doc_data in enumerate(st.session_state.all_docs_data):
            st.sidebar.write(f"**Document {i+1}**: {doc_data['Source']}")

# -------------------- Main App --------------------
st.title("📊Financial Data Extraction Tool Using AI")
st.markdown("Extract financial information from documents and analyze the data")

# Create tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📄 Extraction", "📂 Comparison", "📈 Charts", "📥 Export", "🤖 Chatbot"])

# Tab 1: Extraction
with tab1:
    st.markdown("<h2 style='text-align: center; color: red;'>Document Extraction</h2>", unsafe_allow_html=True)
    
    # File uploader with improved styling
    st.markdown("### 📁 Upload Financial Documents")
    uploaded_files = st.file_uploader(
        "Drag and drop files or click to browse",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        help="Supported formats: PDF, DOCX, TXT"
    )
    
    # Text paste box
    st.markdown("### 📝 Or Paste Text Directly")
    pasted_text = st.text_area("Paste financial text content here:", height=200)
    
    if st.button("🚀 Extract Financial Data", type="primary", use_container_width=True):
        with st.spinner("Extracting financial data..."):
            all_data = []
            
            # Process uploaded files
            if uploaded_files:
                for uploaded_file in uploaded_files:
                    # Extract text
                    text = extract_text_from_file(uploaded_file)
                    
                    if text:
                        # Extract financial data
                        financial_data = extract_financial_data(text)
                        financial_data["Source"] = uploaded_file.name
                        all_data.append(financial_data)
            
            # Process pasted text
            if pasted_text.strip():
                financial_data = extract_financial_data(pasted_text)
                financial_data["Source"] = "Pasted Text"
                all_data.append(financial_data)
            
            # Update session state
            st.session_state.all_docs_data = all_data
            
            # Display success message
            if all_data:
                st.success(f"✅ Successfully extracted data from {len(all_data)} sources!")
                
                # Display results in a neat table format
                for i, data in enumerate(all_data):
                    with st.expander(f"📄 Source {i+1}: {data['Source']}", expanded=(i==0)):
                        # Create a DataFrame for better table formatting
                        display_data = {
                            "Field": [
                                "Company Name", "Financial Year", 
                                "Revenue", "Profit", "Operating Income",
                                "Expenses", "Tax", 
                                "Assets", "Liabilities", "Net Worth",
                                "Cash Flow", 
                                "Current Ratio", "Debt to Equity", "Return on Equity"
                            ],
                            "Value": [
                                data["Company Name"], data["Financial Year"],
                                format_large_numbers(data["Revenue"]), 
                                format_large_numbers(data["Profit"]), 
                                format_large_numbers(data["Operating Income"]),
                                format_large_numbers(data["Expenses"]), 
                                format_large_numbers(data["Tax"]),
                                format_large_numbers(data["Assets"]), 
                                format_large_numbers(data["Liabilities"]), 
                                format_large_numbers(data["Net Worth"]),
                                format_large_numbers(data["Cash Flow"]),
                                data["Current Ratio"], 
                                data["Debt to Equity"], 
                                data["Return on Equity"]
                            ]
                        }
                        
                        # Apply custom CSS for table styling
                        st.markdown("""
                        <style>
                        .custom-table {
                            border: 2px solid black !important;
                            border-collapse: collapse !important;
                        }
                        .custom-table th, .custom-table td {
                            border: 2px solid black !important;
                            font-weight: bold !important;
                            padding: 8px !important;
                        }
                        </style>
                        """, unsafe_allow_html=True)
                        
                        df = pd.DataFrame(display_data)
                        st.markdown(df.to_html(classes='custom-table', index=False), unsafe_allow_html=True)
                        
                        # Add health indicators
                        st.subheader("📊 Financial Health Indicators")
                        health_data = create_health_indicators(data)
                        health_df = pd.DataFrame(health_data)
                        st.markdown(health_df.to_html(classes='custom-table', index=False), unsafe_allow_html=True)
            else:
                st.error("❌ No data extracted. Please provide valid input.")
    
with tab2:
    st.markdown("<h2 style='text-align: center; color: red;'>Document Comparison</h2>", unsafe_allow_html=True)
    
    # Add two text areas for direct comparison
    st.markdown("### 📝 Paste Text for Direct Comparison")
    col1, col2 = st.columns(2)
    
    with col1:
        compare_text1 = st.text_area("First text to compare:", height=200, key="compare1")
    
    with col2:
        compare_text2 = st.text_area("Second text to compare:", height=200, key="compare2")
    
    if st.button("🔍 Compare Texts", type="primary", use_container_width=True):
        if compare_text1.strip() and compare_text2.strip():
            with st.spinner("Comparing texts..."):
                # Extract data from both texts
                data1 = extract_financial_data(compare_text1)
                data1["Source"] = "First Pasted Text"
                
                data2 = extract_financial_data(compare_text2)
                data2["Source"] = "Second Pasted Text"
                
                # Update session state
                st.session_state.all_docs_data = [data1, data2]
                st.success("✅ Texts compared successfully!")
                st.rerun()
        else:
            st.error("❌ Please paste text in both boxes to compare.")
    
    if st.session_state.all_docs_data and len(st.session_state.all_docs_data) > 1:
        all_docs_data = st.session_state.all_docs_data
        
        # Create a comparison table with numbered companies
        st.write("### 📋 Company Comparison")
        
        # Create a list of companies with numbers
        companies_data = []
        for i, doc in enumerate(all_docs_data, 1):
            company_data = {"No.": i, "Company": doc.get("Company Name", f"Document {i}")}
            
            # Add all financial metrics
            for field in ["Revenue", "Profit", "Operating Income", "Expenses", "Tax", "Assets", "Liabilities", "Cash Flow"]:
                value = doc.get(field, "Not found")
                if value != "Not found":
                    try:
                        company_data[field] = format_large_numbers(value)
                    except:
                        company_data[field] = value
                else:
                    company_data[field] = value
                    
            companies_data.append(company_data)
        
        # Create DataFrame and display without index
        companies_df = pd.DataFrame(companies_data)
        st.markdown(companies_df.set_index('No.').to_html(classes='custom-table'), unsafe_allow_html=True)
        
        # Create numeric version for analysis
        df_numeric = pd.DataFrame(all_docs_data)
        for col in ["Revenue", "Profit", "Expenses", "Tax", "Assets", "Liabilities", "Cash Flow", "Net Worth", "Operating Income"]:
            df_numeric[col] = df_numeric[col].apply(clean_numeric)
        
        # Pivot the data for comparison
        compare_df = df_numeric.melt(id_vars=["Company Name", "Source"], 
                                    value_vars=["Revenue", "Profit", "Operating Income", "Expenses", "Tax", 
                                               "Assets", "Liabilities", "Cash Flow"],
                                    var_name="Metric", value_name="Value")
        
        # Display comparison table without Company Name column
        st.write("### 📊 Detailed Metric Comparison")
        pivot_df = compare_df.pivot_table(index="Metric", columns="Company Name", values="Value")

# Format values as currency
        for col in pivot_df.columns:
            pivot_df[col] = pivot_df[col].apply(lambda x: format_large_numbers(x) if pd.notna(x) else "Not found")

# Reset index to make Metric a regular column
        pivot_df.reset_index(inplace=True)

# Rename the Metric column to Financial Metric
        pivot_df.rename(columns={"Metric": "Financial Metric"}, inplace=True)

# Create a new DataFrame without the Company Name column
# We'll manually create the table HTML to have full control
        table_html = """
        <table class='custom-table'>
          <tr>
            <th>Financial Metric</th>
            <th>{company1}</th>
            <th>{company2}</th>
          </tr>
          {rows}
        </table>
        """.format(
            company1=pivot_df.columns[1],
            company2=pivot_df.columns[2],
            rows="".join([
                f"<tr><td>{row['Financial Metric']}</td><td>{row[pivot_df.columns[1]]}</td><td>{row[pivot_df.columns[2]]}</td></tr>"
                for _, row in pivot_df.iterrows()
            ])
        )

# Display the custom HTML table
        st.markdown(table_html, unsafe_allow_html=True)
        # Individual document charts in comparison tab
        st.write("### 📊 Individual Document Charts")
        
        for i, doc_data in enumerate(all_docs_data):
            st.write(f"#### {doc_data.get('Company Name', f'Document {i+1}')}")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Bar chart
                bar_fig = create_comprehensive_bar_chart(doc_data, f"Financial Metrics - {doc_data.get('Company Name', f'Document {i+1}')}")
                if bar_fig:
                    st.pyplot(bar_fig)
                    # Add download button for this chart with unique key
                    buf = BytesIO()
                    bar_fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
                    st.download_button(
                        "⬇ Download Bar Chart (PNG)",
                        data=buf.getvalue(),
                        file_name=f"financial_metrics_bar_chart_{i}.png",
                        mime="image/png",
                        key=f"download_bar_chart_{i}"
                    )
            
            with col2:
                # Pie chart
                pie_fig = create_comprehensive_pie_chart(doc_data, f"Financial Distribution - {doc_data.get('Company Name', f'Document {i+1}')}", size=(8, 6))
                if pie_fig:
                    st.pyplot(pie_fig)
                    # Add download button for this chart with unique key
                    buf = BytesIO()
                    pie_fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
                    st.download_button(
                        "⬇ Download Pie Chart (PNG)",
                        data=buf.getvalue(),
                        file_name=f"financial_metrics_pie_chart_{i}.png",
                        mime="image/png",
                        key=f"download_pie_chart_{i}"
                    )
        
        # Comparison charts for each metric - Now in side-by-side layout
        st.write("### 📈 Metric Comparisons")
        metrics = ["Revenue", "Profit", "Operating Income", "Assets", "Liabilities", "Cash Flow", "Return on Equity"]
        
        # Create two columns for side-by-side charts
        col1, col2 = st.columns(2)
        
        # Place charts in columns
        for i, metric in enumerate(metrics):
            comp_fig = create_comparison_chart(all_docs_data, metric, figsize=(10, 6))
            if comp_fig:
                # Alternate between columns
                if i % 2 == 0:
                    with col1:
                        st.pyplot(comp_fig)
                else:
                    with col2:
                        st.pyplot(comp_fig)
        
        # Health metrics comparison
        st.write("### 💪 Health Metrics Comparison")
        health_data = []
        
        for i, doc in enumerate(all_docs_data, 1):
            health_metrics = calculate_financial_health(
                doc.get("Revenue"),
                doc.get("Profit"),
                doc.get("Expenses"),
                doc.get("Assets"),
                doc.get("Liabilities"),
                doc.get("Net Worth")  # Added Net Worth parameter
            )
            
            health_row = {"No.": i, "Company": doc.get("Company Name", f"Document {i}")}
            for k, v in health_metrics.items():
                health_row[k] = v
            
            health_data.append(health_row)
        
        health_df = pd.DataFrame(health_data)
        if not health_df.empty:
            # Create display version
            health_display_df = health_df.copy()
            
            # Display health metrics table without index
            st.markdown(health_display_df.set_index('No.').to_html(classes='custom-table'), unsafe_allow_html=True)
            
            # Create health metrics comparison chart (only for numeric values)
            numeric_health_data = []
            for i, doc in enumerate(all_docs_data, 1):
                health_row = {"No.": i, "Company": doc.get("Company Name", f"Document {i}")}
                
                # Extract numeric values from health metrics
                health_metrics = calculate_financial_health(
                    doc.get("Revenue"),
                    doc.get("Profit"),
                    doc.get("Expenses"),
                    doc.get("Assets"),
                    doc.get("Liabilities"),
                    doc.get("Net Worth")  # Added Net Worth parameter
                )
                
                for metric in ["Profit Margin", "Return on Assets", "Return on Equity"]:
                    if metric in health_metrics and health_metrics[metric] != "N/A":
                        try:
                            # Remove % sign and convert to float
                            health_row[metric] = float(health_metrics[metric].strip('%'))
                        except:
                            health_row[metric] = 0
                    else:
                        health_row[metric] = 0
                
                numeric_health_data.append(health_row)
            
            numeric_health_df = pd.DataFrame(numeric_health_data)
            
            if not numeric_health_df.empty and len(numeric_health_df) > 1:
                fig, ax = plt.subplots(figsize=(12, 8))
                
                # Plot each health metric for all companies
                health_metrics = ["Profit Margin", "Return on Assets", "Return on Equity"]
                companies = numeric_health_df["Company"].unique()
                
                width = 0.8 / len(companies)
                x = range(len(health_metrics))
                
                # Use different colors for each company
                colors = ['#4CAF50', '#2196F3', '#FF9800', '#F44336', '#9C27B0', '#607D8B']
                
                for i, company in enumerate(companies):
                    values = []
                    for metric in health_metrics:
                        company_data = numeric_health_df[numeric_health_df["Company"] == company]
                        if not company_data.empty and not pd.isna(company_data[metric].values[0]):
                            values.append(company_data[metric].values[0])
                        else:
                            values.append(0)
                    
                    ax.bar([pos + i * width for pos in x], values, width, label=company, color=colors[i % len(colors)])
                
                ax.set_xlabel('Health Metrics', fontweight='bold')
                ax.set_ylabel('Percentage (%)', fontweight='bold')
                ax.set_title('Health Metrics Comparison', fontweight='bold', fontsize=16)
                ax.set_xticks([pos + width * (len(companies) - 1) / 2 for pos in x])
                ax.set_xticklabels(health_metrics)
                ax.legend()
                plt.xticks(rotation=45)
                plt.tight_layout()
                
                st.pyplot(fig)
    else:
        st.info("ℹ️ Upload at least 2 documents to enable comparison features.")

with tab3:
    st.markdown("<h2 style='text-align: center; color: red;'>Data Visualization</h2>", unsafe_allow_html=True)
    
    if st.session_state.all_docs_data:
        all_docs_data = st.session_state.all_docs_data
        
        # Bar charts
        st.write("### 📊 Financial Metrics Visualization")
        
        if len(all_docs_data) == 1:
            # Single document - show comprehensive charts
            doc_data = all_docs_data[0]
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Bar chart with all financial metrics
                bar_fig = create_comprehensive_bar_chart(doc_data, "Financial Metrics Overview")
                if bar_fig:
                    st.pyplot(bar_fig)
                    # Add download button for this chart with unique key
                    buf = BytesIO()
                    bar_fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
                    st.download_button(
                        "⬇ Download Bar Chart (PNG)",
                        data=buf.getvalue(),
                        file_name="financial_metrics_bar_chart.png",
                        mime="image/png",
                        key="download_bar_chart_single"
                    )
                else:
                    st.info("Not enough data to create a bar chart")
# ... (previous code remains the same)

# In the Charts tab (tab3), fix the pie chart title:
            with col2:
                # Pie chart
                pie_fig = create_comprehensive_pie_chart(doc_data, "Financial Metrics Distribution", size=(8, 6))
                if pie_fig:
                    st.pyplot(pie_fig)
                    # Add download button for this chart with unique key
                    buf = BytesIO()
                    pie_fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
                    st.download_button(
                        "⬇ Download Pie Chart (PNG)",
                        data=buf.getvalue(),
                        file_name="financial_metrics_pie_chart.png",
                        mime="image/png",
                        key="download_pie_chart_single"
                    )
        
        # Trend chart (if multiple years available)
        st.write("### 📈 Yearly Trends")
        trend_fig = create_trend_chart(all_docs_data)
        if trend_fig:
            st.pyplot(trend_fig)
            # Add download button for this chart with unique key
            buf = BytesIO()
            trend_fig.savefig(buf, format="png", dpi=300, bbox_inches="tight")
            st.download_button(
                "⬇ Download Trend Chart (PNG)",
                data=buf.getvalue(),
                file_name="yearly_trend_chart.png",
                mime="image/png",
                key="download_trend_chart"
            )
        else:
            st.info("Not enough yearly data to show trends")
            

# Tab 4: Export
with tab4:
    st.markdown("<h2 style='text-align: center; color: red;'>Data Export</h2>", unsafe_allow_html=True)
    
    if st.session_state.all_docs_data:
        all_docs_data = st.session_state.all_docs_data
        df = pd.DataFrame(all_docs_data)
        
        # Download all data as CSV
        st.write("### 📊 Download Extracted Data")
        
        all_data_csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇ Download All Data (CSV)", 
            all_data_csv, 
            "all_financial_data.csv", 
            "text/csv",
            key="download_all_csv",
            use_container_width=True
        )
        
        # Download PDF report
        pdf_bytes = create_pdf_report(all_docs_data)
        st.download_button(
            "⬇ Download Full Report (PDF)",
            data=pdf_bytes,
            file_name="financial_report.pdf",
            mime="application/pdf",
            key="download_pdf_report",
            use_container_width=True
        )
        
        # Display the data for preview without index
        st.write("### 👀 Data Preview")
        st.markdown(df.to_html(classes='custom-table', index=False), unsafe_allow_html=True)
    else:
        st.info("ℹ️ Extract financial data first to enable export options.")

# ... (previous code remains the same)

# In the Chatbot tab (tab5):
with tab5:
    st.markdown("<h2 style='text-align: center; color: red;'>Financial Assistant</h2>", unsafe_allow_html=True)
    
    if st.session_state.all_docs_data:
        # Display chat messages from history on app rerun
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        # React to user input
        if prompt := st.chat_input("Ask a question about the financial data..."):
            # Display user message in chat message container
            st.chat_message("user").markdown(prompt)
            # Add user message to chat history
            st.session_state.messages.append({"role": "user", "content": prompt})
            
            # Get chatbot response
            response = get_chatbot_response(prompt, st.session_state.all_docs_data)
            
            # Display assistant response in chat message container
            with st.chat_message("assistant"):
                st.markdown(response)
            # Add assistant response to chat history
            st.session_state.messages.append({"role": "assistant", "content": response})
        
        # Add clear chat button outside the chat input context
        if st.session_state.messages:
            if st.button("🗑️ Clear Chat History", use_container_width=True, key="clear_chat"):
                st.session_state.messages = []
                st.rerun()
    else:
        st.info("ℹ️ Extract financial data first to chat with the financial assistant.")