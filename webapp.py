from flask import Flask, request, redirect, url_for, session, send_file
import pandas as pd
import re
import json
import os
from io import StringIO
import pdfplumber
import camelot

app = Flask(__name__)
app.secret_key = 'expense-tracker-secret-key-2026'

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

MAPPINGS_FILE = "user_mappings.json"
CATEGORIES = [
    "Rent", "Maid/Cook", "Family", "Food", "Groceries", 
    "Shopping", "Transport", "Entertainment", 
    "Investments", "Travel", "Friends", "Others"
]

GLOBAL_RULES = {
    # Food - Restaurants & Food Delivery
    'SWIGGY': 'Food', 'ZOMATO': 'Food', 'HUNGERBOX': 'Food', 
    'BURRITO': 'Food', 'MC DONALDS': 'Food', 'MCDONALD': 'Food', 'RAASA': 'Food', 'MAAY': 'Food',
    'DOMINOS': 'Food', 'DOMINO': 'Food', 'PIZZA HUT': 'Food', 'PIZZAHUT': 'Food',
    'KFC': 'Food', 'BURGER KING': 'Food', 'SUBWAY': 'Food', 'STARBUCKS': 'Food',
    'CHAAYOS': 'Food', 'HALDIRAM': 'Food', 'BARBEQUE': 'Food', 'BBQ': 'Food',
    'BIRYANI': 'Food', 'BEHROUZ': 'Food', 'FAASOS': 'Food', 'EATFIT': 'Food',
    'DISTRICT D': 'Food', 'DISTRICT DINE': 'Food', 'DISTRICT DININ': 'Food',
    'SMARTQ': 'Food', 'SMART Q': 'Food',
    'VENDIMAN': 'Food', 'VIJETA': 'Food', 'VIJETHA': 'Groceries',
    'FILTER CO': 'Food', 'FILTER COFFEE': 'Food',
    'CHAI POINT': 'Food', 'THIRD WAVE': 'Food', 'BLUE TOKAI': 'Food',
    'BASKIN': 'Food', 'NATURAL ICE': 'Food', 'AMUL': 'Food',
    'CAFE': 'Food', 'RESTAURANT': 'Food', 'DHABA': 'Food',
    'DINE': 'Food', 'EATERY': 'Food', 'KITCHEN': 'Food', 'CANTEEN': 'Food',
    'FRESHMENU': 'Food', 'BOX8': 'Food', 'REBEL FOOD': 'Food',
    'CCD': 'Food', 'COFFEE DAY': 'Food',
    'DUNKIN': 'Food', 'KRISPY': 'Food', 'TACO BELL': 'Food',
    'WOW MOMO': 'Food', 'MOMO': 'Food', 'ROLLS': 'Food',
    'ZERO40': 'Food', 'BREWERY': 'Food', 'LIQUOR': 'Food', 'B THE LIQU': 'Food',
    'DELHI SWEE': 'Food', 'SWEET': 'Food', 'BAKERY': 'Food',
    'BOTTLE LAB': 'Food', 'CALIFORNIA': 'Food', 'SIRI RESTA': 'Food',
    'ABR CAFE': 'Food', 'STOP N GO': 'Food', 'WATERWALA': 'Food',
    
    # Groceries
    'ZEPTO': 'Groceries', 'BLINKIT': 'Groceries', 'BIGBASKET': 'Groceries',
    'DUNZO': 'Groceries', 'JIOMART': 'Groceries', 'DMART': 'Groceries', 'D MART': 'Groceries',
    'RELIANCE': 'Groceries', 'SPENCER': 'Groceries', 'MORE SUPER': 'Groceries',
    'NATURE BASKET': 'Groceries', 'STAR BAZAAR': 'Groceries', 'SPAR': 'Groceries',
    'RATNADEEP': 'Groceries', 'HERITAGE': 'Groceries', 'NILGIRIS': 'Groceries',
    'LICIOUS': 'Groceries', 'FRESHO': 'Groceries', 'COUNTRY DELIGHT': 'Groceries',
    'MILKBASKET': 'Groceries', 'SUPR DAILY': 'Groceries', 'DAILY NEEDS': 'Groceries',
    'SWIGGY INST': 'Groceries', 'INSTAMART': 'Groceries',
    
    # Shopping - Online & Retail
    'AMAZON': 'Shopping', 'MYNTRA': 'Shopping', 'FLIPKART': 'Shopping', 'OYELA': 'Shopping',
    'AJIO': 'Shopping', 'MEESHO': 'Shopping', 'SNAPDEAL': 'Shopping', 'TATA CLIQ': 'Shopping',
    'NYKAA': 'Shopping', 'PURPLLE': 'Shopping', 'MAMAEARTH': 'Shopping',
    'CROMA': 'Shopping', 'VIJAY SALES': 'Shopping', 'RELIANCE DIG': 'Shopping',
    'DECATHLON': 'Shopping', 'IKEA': 'Shopping', 'PEPPERFRY': 'Shopping', 'URBAN LADDER': 'Shopping',
    'ZARA': 'Shopping', 'H&M': 'Shopping', 'UNIQLO': 'Shopping', 'LEVI': 'Shopping',
    'WESTSIDE': 'Shopping', 'PANTALOONS': 'Shopping', 'LIFESTYLE': 'Shopping',
    'SHOPPERS STOP': 'Shopping', 'CENTRAL': 'Shopping', 'TRENDS': 'Shopping',
    'FIRST CRY': 'Shopping', 'FIRSTCRY': 'Shopping',
    
    # Transport - Cabs, Bikes, Buses
    'UBER': 'Transport', 'OLA': 'Transport', 'RAPIDO': 'Transport', 'REDBUS': 'Transport',
    'ZOOMCAR': 'Transport', 'ZOOM CAR': 'Transport',
    'DRIVEZY': 'Transport', 'REVV': 'Transport', 'BOUNCE': 'Transport', 'VOGO': 'Transport',
    'YULU': 'Transport', 'METRO': 'Transport', 'IRCTC': 'Transport',
    'IXIGO': 'Transport', 'ABHIBUS': 'Transport', 'TSRTC': 'Transport', 'APSRTC': 'Transport',
    'BMTC': 'Transport', 'NAMMA METRO': 'Transport',
    'PARKING': 'Transport', 'TOLL': 'Transport', 'FASTAG': 'Transport',
    'PETROL': 'Transport', 'DIESEL': 'Transport', 'FUEL': 'Transport',
    'HP PETROL': 'Transport', 'INDIAN OIL': 'Transport', 'BPCL': 'Transport', 'HPCL': 'Transport',
    'USHA PETRO': 'Transport',
    
    # Entertainment - Subscriptions & Events
    'NETFLIX': 'Entertainment', 'SPOTIFY': 'Entertainment', 'PRIME': 'Entertainment', 'APPLE ME': 'Entertainment',
    'HOTSTAR': 'Entertainment', 'DISNEY': 'Entertainment', 'JIOCINEMA': 'Entertainment',
    'YOUTUBE': 'Entertainment', 'GOOGLE PLAY': 'Entertainment', 'GOOGLE PLA': 'Entertainment', 'APPLE.COM': 'Entertainment',
    'SONYLIV': 'Entertainment', 'ZEE5': 'Entertainment', 'VOOT': 'Entertainment', 'ALT BALAJI': 'Entertainment',
    'BOOKMYSHOW': 'Entertainment', 'BIGTREE': 'Entertainment', 'BOOK MY SHOW': 'Entertainment',
    'PVR': 'Entertainment', 'INOX': 'Entertainment', 'MOVIE TIME': 'Entertainment', 'MOVIE': 'Entertainment',
    'GAMING': 'Entertainment', 'STEAM': 'Entertainment', 'PLAYSTATION': 'Entertainment',
    'AUDIBLE': 'Entertainment', 'KINDLE': 'Entertainment',
    
    # Investments & Finance
    'ZERODHA': 'Investments', 'ICCL ZER': 'Investments', 'GROWW': 'Investments',
    'KUVERA': 'Investments', 'COIN': 'Investments', 'PAYTM MONEY': 'Investments',
    'UPSTOX': 'Investments', 'ANGEL': 'Investments', 'MOTILAL': 'Investments',
    'ICICI DIRECT': 'Investments', 'ICICI SEC': 'Investments', 'ICICI PRUDE': 'Investments',
    'HDFC SEC': 'Investments', 'HDFC MUTUAL': 'Investments', 'HDFC LIFE': 'Investments',
    'SBI MUTUAL': 'Investments', 'SBI LIFE': 'Investments', 'SBI SEC': 'Investments',
    'AXIS SEC': 'Investments', 'AXIS MUTUAL': 'Investments',
    'KOTAK SEC': 'Investments', 'KOTAK MUTUAL': 'Investments',
    'LIC': 'Investments', 'MUTUAL FUND': 'Investments', 'MF UTILITY': 'Investments',
    'BANK ACC': 'Investments', 'FIXED DEPOSIT': 'Investments', 'FD': 'Investments',
    'INSURANCE': 'Investments', 'POLICY': 'Investments',
    'INDIAN CLE': 'Investments', 'ICCL': 'Investments',
    
    # Rent & Housing
    'RENTOMOJO': 'Rent', 'MYGATE': 'Rent', 'NOBROKER': 'Rent',
    'RENT': 'Rent', 'MAINTENANCE': 'Rent', 'SOCIETY': 'Rent',
    'HOUSING': 'Rent', 'APARTMENT': 'Rent',
    'ELECTRICITY': 'Rent', 'ELECTRIC BILL': 'Rent',
    'WATER BILL': 'Rent', 'GAS BILL': 'Rent', 'PIPED GAS': 'Rent',
    'BESCOM': 'Rent', 'TSSPDCL': 'Rent', 'APSPDCL': 'Rent',
    'BROADBAND': 'Rent', 'WIFI': 'Rent', 'ACT FIBERNET': 'Rent',
    'AIRTEL': 'Rent', 'JIO': 'Rent', 'VI ': 'Rent', 'VODAFONE': 'Rent',
    
    # Travel - Hotels & Flights
    'HOTEL': 'Travel', 'KEYS HOT': 'Travel', 'VMRDA': 'Travel',
    'MAKEMYTRIP': 'Travel', 'MMT': 'Travel', 'GOIBIBO': 'Travel',
    'BOOKING.COM': 'Travel', 'AIRBNB': 'Travel', 'OYO': 'Travel',
    'YATRA': 'Travel', 'CLEARTRIP': 'Travel', 'EASEMYTRIP': 'Travel',
    'INDIGO': 'Travel', 'SPICEJET': 'Travel', 'AIR INDIA': 'Travel', 'VISTARA': 'Travel',
    'AKASA': 'Travel', 'AIR ASIA': 'Travel',
    'RESORT': 'Travel', 'LODGE': 'Travel', 'GUEST HOUSE': 'Travel',
    'FLIGHT': 'Travel', 'AIRLINE': 'Travel', 'AIRPORT': 'Travel',
    'AGODA': 'Travel', 'DASPALLA': 'Travel',
    
    # Health & Medical
    'PHARMACY': 'Others', 'APOLLO': 'Others', 'MEDPLUS': 'Others',
    'PHARMEASY': 'Others', 'NETMEDS': 'Others', '1MG': 'Others',
    'PRACTO': 'Others', 'HOSPITAL': 'Others', 'CLINIC': 'Others', 'DOCTOR': 'Others',
    'GYM': 'Others', 'CULT.FIT': 'Others', 'CULT FIT': 'Others',
    
    # Education
    'UDEMY': 'Others', 'COURSERA': 'Others', 'SKILLSHARE': 'Others',
    'UNACADEMY': 'Others', 'BYJU': 'Others', 'LINKEDIN LEARN': 'Others',
    
    # Banks & Financial Services (transfers, not spending)
    'AXIS BANK': 'Investments', 'HDFC BANK': 'Investments', 'SBI BANK': 'Investments',
    'ICICI BANK': 'Investments', 'KOTAK BANK': 'Investments', 'YES BANK': 'Investments',
    'IDFC BANK': 'Investments', 'FEDERAL BANK': 'Investments', 'CANARA BANK': 'Investments',
    'BOB BANK': 'Investments', 'PNB BANK': 'Investments', 'UNION BANK': 'Investments',
    'ICICI MERC': 'Investments', 'VISA KHAPA': 'Shopping',
}

BASE_STYLE = '''
<style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    body { 
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        min-height: 100vh; padding: 20px;
    }
    .container { max-width: 1000px; margin: 0 auto; }
    h1 { color: white; text-align: center; margin-bottom: 20px; font-size: 2em; }
    
    .card { 
        background: white; border-radius: 15px; padding: 25px; 
        margin-bottom: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    }
    .card h2 { color: #333; margin-bottom: 15px; border-bottom: 2px solid #667eea; padding-bottom: 10px; }
    
    .summary-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }
    .summary-item { 
        background: linear-gradient(135deg, #f5f7fa 0%, #e4e8eb 100%);
        padding: 20px; border-radius: 10px; text-align: center;
    }
    .summary-item.salary { background: linear-gradient(135deg, #a8edea 0%, #fed6e3 100%); }
    .summary-item.spent { background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 100%); }
    .summary-item.balance { background: linear-gradient(135deg, #a1c4fd 0%, #c2e9fb 100%); }
    .summary-item .label { font-size: 0.9em; color: #666; }
    .summary-item .value { font-size: 1.8em; font-weight: bold; color: #333; }
    
    .category-list { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 10px; }
    .category-item { 
        display: flex; justify-content: space-between; align-items: center;
        padding: 12px 15px; background: #f8f9fa; border-radius: 8px;
        border-left: 4px solid #667eea;
    }
    .category-item .name { font-weight: 500; }
    .category-item .amount { font-weight: bold; color: #667eea; }
    
    table { width: 100%; border-collapse: collapse; }
    th, td { padding: 12px; text-align: left; border-bottom: 1px solid #eee; }
    th { background: #667eea; color: white; }
    tr:hover { background: #f5f5f5; }
    .amount { font-weight: bold; }
    
    .tag { 
        display: inline-block; padding: 3px 10px; border-radius: 15px; 
        font-size: 0.8em; background: #e0e0e0;
    }
    .tag.Rent { background: #ffcdd2; }
    .tag.Food { background: #fff9c4; }
    .tag.Groceries { background: #c8e6c9; }
    .tag.Shopping { background: #bbdefb; }
    .tag.Transport, .tag.Auto { background: #d1c4e9; }
    .tag.Friends { background: #f8bbd9; }
    .tag.Family { background: #b2dfdb; }
    .tag.Investments { background: #ffe0b2; }
    .tag.Entertainment { background: #e1bee7; }
    .tag.Others { background: #cfd8dc; }
    
    .uncategorized { background: #fff3e0; border: 2px dashed #ff9800; }
    select { padding: 5px 10px; border-radius: 5px; border: 1px solid #ddd; }
    button { 
        padding: 8px 15px; background: #667eea; color: white; 
        border: none; border-radius: 5px; cursor: pointer;
    }
    button:hover { background: #5a6fd6; }
    
    .credits-section { margin-top: 20px; }
    .credit-item { display: flex; justify-content: space-between; padding: 10px; background: #e8f5e9; border-radius: 5px; margin: 5px 0; }
    .credit-item .amount { color: #2e7d32; }
    
    .nav { text-align: center; margin-bottom: 20px; }
    .nav a { color: white; margin: 0 15px; text-decoration: none; font-weight: 500; }
    .nav a:hover { text-decoration: underline; }
</style>
'''

def load_user_mappings():
    if os.path.exists(MAPPINGS_FILE):
        with open(MAPPINGS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_user_mappings(mappings):
    with open(MAPPINGS_FILE, 'w') as f:
        json.dump(mappings, f, indent=2)

def clean_amount(value):
    if pd.isna(value) or value == '-' or value == '' or value is None:
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).replace(',', '').strip()
    if not cleaned:
        return 0.0
    try:
        return float(cleaned)
    except ValueError:
        # Try to extract a number from the string
        match = re.search(r'[\d,]+\.?\d*', str(value).replace(',', ''))
        if match:
            try:
                return float(match.group())
            except ValueError:
                return 0.0
        return 0.0

def extract_name(desc):
    desc = str(desc)
    match = re.search(r'/([A-Z][a-zA-Z\s]{2,15})/', desc)
    if match:
        return match.group(1).strip().upper()
    # Try to find name after common patterns
    for pattern in ['to ', 'from ', 'paid to ', 'received from ', 'upi-', 'imps-']:
        if pattern in desc.lower():
            idx = desc.lower().find(pattern) + len(pattern)
            name = desc[idx:idx+20].split('/')[0].split('-')[0].strip()
            if name:
                return name.upper()[:15]
    return desc[30:45].strip() if len(desc) > 30 else desc[:15]

def load_csv(filepath):
    # Try to auto-detect CSV format
    df_raw = pd.read_csv(filepath, header=None)
    transactions = []
    
    # Check if first row is header
    first_row = df_raw.iloc[0].astype(str).str.lower()
    header_str = ' '.join(first_row)
    has_header = any(word in header_str for word in ['date', 'description', 'debit', 'credit', 'amount'])
    start_row = 1 if has_header else 0
    
    # Detect column indices from header
    col_map = {}
    if has_header:
        for i, col in enumerate(first_row):
            col_lower = col.lower()
            if 'date' in col_lower and 'date' not in col_map:
                col_map['date'] = i
            elif 'desc' in col_lower or 'narr' in col_lower or 'particular' in col_lower:
                col_map['desc'] = i
            elif 'debit' in col_lower or 'withdrawal' in col_lower:
                col_map['debit'] = i
            elif 'credit' in col_lower or 'deposit' in col_lower:
                col_map['credit'] = i
            elif 'amount' in col_lower:
                col_map['amount'] = i
            elif 'type' in col_lower:
                col_map['type'] = i
    
    for idx in range(start_row, len(df_raw)):
        row = df_raw.iloc[idx]
        
        # Get date from first column or mapped column
        date_col = col_map.get('date', 0)
        first_col = str(row[date_col]) if pd.notna(row[date_col]) else ''
        
        # Try different date formats
        date_val = None
        for date_pattern, date_format in [
            (r'\d{2}/\d{2}/\d{4}', '%d/%m/%Y'),
            (r'\d{2}-\d{2}-\d{4}', '%d-%m-%Y'),
            (r'\d{4}-\d{2}-\d{2}', '%Y-%m-%d'),
            (r'\d{2}/\d{2}/\d{2}', '%d/%m/%y'),
        ]:
            if re.match(date_pattern, first_col):
                try:
                    date_val = pd.to_datetime(first_col, format=date_format)
                    break
                except:
                    continue
        
        if date_val:
            # Get description
            desc_col = col_map.get('desc', 1 if len(row) > 1 else 0)
            desc = str(row[desc_col]) if pd.notna(row[desc_col]) else ''
            
            # Get debit/credit
            debit, credit = 0.0, 0.0
            
            # Check if single Amount + Type format
            if 'amount' in col_map and 'type' in col_map:
                amount = clean_amount(row[col_map['amount']])
                txn_type = str(row[col_map['type']]).lower()
                if 'credit' in txn_type or 'cr' in txn_type or 'deposit' in txn_type:
                    credit = amount
                else:
                    debit = amount
            # Check separate Debit/Credit columns
            elif 'debit' in col_map:
                debit = clean_amount(row[col_map['debit']])
                if 'credit' in col_map:
                    credit = clean_amount(row[col_map['credit']])
            # Fallback: scan for numeric columns
            else:
                for i in range(2, min(len(row), 8)):
                    val = clean_amount(row[i])
                    if val > 0:
                        if i == 4 or (has_header and 'debit' in str(df_raw.iloc[0][i]).lower()):
                            debit = val
                        elif i == 5 or (has_header and 'credit' in str(df_raw.iloc[0][i]).lower()):
                            credit = val
                        elif debit == 0:
                            debit = val
                        else:
                            credit = val
            
            transactions.append({
                'Date': date_val,
                'Description': desc,
                'Debit': debit,
                'Credit': credit,
            })
    
    if not transactions:
        raise ValueError("No valid transactions found in CSV")
    
    df = pd.DataFrame(transactions)
    return df

def load_pdf(filepath):
    """Parse PDF bank statement using both pdfplumber and Camelot for best results"""
    
    # First try Camelot (best for bank statements with tables)
    try:
        print("Trying Camelot extraction...")
        transactions = load_pdf_with_camelot(filepath)
        if transactions:
            # Remove duplicates (Camelot stream can extract same data multiple times)
            df = pd.DataFrame(transactions)
            df['_dedup'] = df['Date'].astype(str) + '|' + df['Description'].str[:50] + '|' + df['Debit'].astype(str) + '|' + df['Credit'].astype(str)
            df = df.drop_duplicates(subset='_dedup', keep='first').drop(columns='_dedup').reset_index(drop=True)
            print(f"Camelot found {len(df)} transactions (after deduplication)")
            return df
    except Exception as e:
        print(f"Camelot failed: {e}")
    
    # Fallback to pdfplumber (your original method)
    try:
        print("Trying pdfplumber extraction...")
        return load_pdf_with_pdfplumber(filepath)
    except Exception as e:
        print(f"pdfplumber failed: {e}")
        raise ValueError("Could not extract transactions from PDF. Try converting to CSV first.")

def load_pdf_with_camelot(filepath):
    """Extract tables using Camelot (best for bank statements)"""
    transactions = []
    
    # Try lattice method first (for PDFs with borders)
    try:
        tables = camelot.read_pdf(filepath, pages='all', flavor='lattice')
        if tables and len(tables) > 0:
            for i, table in enumerate(tables):
                df = table.df
                if len(df) > 1:  # Has data beyond header
                    parsed = parse_camelot_table(df)
                    transactions.extend(parsed)
    except Exception:
        pass
    
    # If lattice didn't work, try stream method (for text-only PDFs)
    if not transactions:
        try:
            tables = camelot.read_pdf(filepath, pages='all', flavor='stream')
            if tables and len(tables) > 0:
                for i, table in enumerate(tables):
                    df = table.df
                    if len(df) > 1:
                        parsed = parse_camelot_table(df)
                        transactions.extend(parsed)
        except Exception:
            pass
    
    return transactions

def parse_camelot_table(df):
    """Parse a Camelot-extracted table into transaction format"""
    transactions = []
    
    # Find header rows by looking for date/amount columns
    # Some bank statements have multi-row headers (e.g., 3 rows)
    header_end = 0
    col_map = {}
    
    # Scan first few rows to build column mapping from potentially multi-row headers
    header_text_per_col = {}  # Accumulate header text per column
    for idx in range(min(5, len(df))):
        row = df.iloc[idx]
        row_text = ' '.join([str(cell).lower() for cell in row if pd.notna(cell) and str(cell).strip()])
        
        # Check if this row is part of the header
        is_header_row = any(word in row_text for word in ['date', 'transaction', 'debit', 'credit', 'withdrawal', 'deposit', 'narration', 'particular', 'remark', 's no', 'cheque', 'balance'])
        
        if is_header_row:
            header_end = idx
            for i, cell in enumerate(row):
                cell_str = str(cell).strip()
                if cell_str and cell_str != 'nan':
                    if i not in header_text_per_col:
                        header_text_per_col[i] = ''
                    header_text_per_col[i] += ' ' + cell_str.lower()
        
        # Check if this row has actual date data (means header is done)
        for i, cell in enumerate(row):
            cell_str = str(cell).strip()
            if re.match(r'\d{2}[./-]\d{2}[./-]\d{2,4}', cell_str):
                if idx > 0:  # Don't treat first row as data
                    header_end = idx - 1
                break
    
    # Build column map from accumulated header text
    # Process in priority order to avoid conflicts
    for i, text in header_text_per_col.items():
        text = text.strip()
        if 's no' in text and 's_no' not in col_map:
            col_map['s_no'] = i
    
    for i, text in header_text_per_col.items():
        text = text.strip()
        if 'date' in text and 'date' not in col_map:
            col_map['date'] = i
    
    for i, text in header_text_per_col.items():
        text = text.strip()
        if 'cheque' in text or 'chq' in text:
            col_map['cheque'] = i
    
    for i, text in header_text_per_col.items():
        text = text.strip()
        if i in col_map.values():
            continue  # Skip already mapped columns
        if any(w in text for w in ['remark', 'narr', 'particular', 'desc']):
            col_map['desc'] = i
    
    for i, text in header_text_per_col.items():
        text = text.strip()
        if i in col_map.values():
            continue
        if 'withdrawal' in text or ('debit' in text and 'amount' in text):
            col_map['debit'] = i
    
    for i, text in header_text_per_col.items():
        text = text.strip()
        if i in col_map.values():
            continue
        if ('deposit' in text or 'credit' in text) and 'balance' not in text:
            col_map['credit'] = i
    
    # If no date column found from headers, detect from data
    if 'date' not in col_map:
        for idx in range(header_end + 1, min(header_end + 10, len(df))):
            row = df.iloc[idx]
            for i, cell in enumerate(row):
                cell_str = str(cell).strip()
                if re.match(r'\d{2}[./-]\d{2}[./-]\d{2,4}', cell_str):
                    col_map['date'] = i
                    break
            if 'date' in col_map:
                break
    
    # If no desc column found, detect from data (look for long text)
    if 'desc' not in col_map:
        for idx in range(header_end + 1, min(header_end + 10, len(df))):
            row = df.iloc[idx]
            for i, cell in enumerate(row):
                cell_str = str(cell).strip()
                if (cell_str and cell_str != 'nan' and len(cell_str) > 5 and 
                    not re.match(r'^[\d.,\- ]+$', cell_str) and i != col_map.get('date')):
                    col_map['desc'] = i
                    break
            if 'desc' in col_map:
                break
    
    if 'date' not in col_map:
        return transactions
    
    # Process data rows - handle multi-row transactions
    # Real bank statement pattern (ICICI etc.):
    #   Row N:   "UPI/Swiggy Ins/swiggyinstamar/Debit"     ← description (starts with UPI/ or similar)
    #   Row N+1: S.No=1, Date=23.01.2026, Amount=304.00    ← date/amount row
    #   Row N+2: "Mone/YesBank_Ye/602344328206/..."         ← bank reference (IGNORE)
    #   Row N+3: "74329a84becd660ad5ceb"                     ← more reference (IGNORE)
    #   Row N+4: "UPI/Blinkit/blinkit.payu@h/..."           ← NEXT transaction description
    #   Row N+5: S.No=2, Date=23.01.2026, Amount=494.00    ← next date/amount
    #
    # Key insight: Only the row starting with UPI/, NEFT/, IMPS/, etc. is the real description.
    # Everything else after the date row is bank reference junk.
    
    # Strategy: First pass - collect all description rows (UPI/NEFT/IMPS lines) 
    # and date/amount rows separately, then match them.
    
    desc_prefix_patterns = ['UPI/', 'NEFT/', 'IMPS/', 'RTGS/', 'BIL/', 'INF/', 'MMT/',
                            'ONL/', 'VPS/', 'IPS/', 'ATM/', 'NFS/', 'PAY/', 'ACH/',
                            'RCHG/', 'BPAY/', 'BBPS/', 'INFT/', 'EBA/', 'NACH/']
    
    date_patterns = [
        (r'\d{2}/\d{2}/\d{4}', '%d/%m/%Y'),
        (r'\d{2}-\d{2}-\d{4}', '%d-%m-%Y'),
        (r'\d{2}\.\d{2}\.\d{4}', '%d.%m.%Y'),
        (r'\d{4}-\d{2}-\d{2}', '%Y-%m-%d'),
        (r'\d{2}/\d{2}/\d{2}', '%d/%m/%y'),
        (r'\d{2}-[A-Za-z]{3}-\d{4}', '%d-%b-%Y'),
        (r'\d{2}-[A-Za-z]{3}-\d{2}', '%d-%b-%y'),
        (r'\d{2}\.\d{2}\.\d{2}', '%d.%m.%y'),
    ]
    
    # Collect events: description rows and date/amount rows
    events = []  # list of ('desc', text, idx) or ('date', date_val, debit, credit, idx)
    
    for idx in range(header_end + 1, len(df)):
        row = df.iloc[idx]
        
        # Try to get date from this row
        date_col = col_map.get('date', 0)
        date_str = str(row.iloc[date_col]).strip() if date_col < len(row) and pd.notna(row.iloc[date_col]) else ''
        
        # Parse date
        date_val = None
        if date_str and date_str != 'nan':
            for date_pattern, date_format in date_patterns:
                if re.match(date_pattern, date_str):
                    try:
                        date_val = pd.to_datetime(date_str, format=date_format)
                        break
                    except:
                        continue
        
        # Get description text from this row
        desc_text = ''
        desc_col = col_map.get('desc')
        if desc_col is not None and desc_col < len(row):
            cell_val = row.iloc[desc_col]
            if pd.notna(cell_val) and str(cell_val).strip() and str(cell_val).strip() != 'nan':
                desc_text = str(cell_val).strip()
        
        if not desc_text:
            for i, cell in enumerate(row):
                if i == date_col or i == col_map.get('debit') or i == col_map.get('credit') or i == col_map.get('s_no'):
                    continue
                if i == len(row) - 1:
                    continue
                cell_str = str(cell).strip() if pd.notna(cell) else ''
                if (cell_str and cell_str != 'nan' and len(cell_str) > 3 and
                    not re.match(r'^[\d.,\- ]+$', cell_str)):
                    desc_text = cell_str
                    break
        
        # Get amounts
        debit, credit = 0.0, 0.0
        if 'debit' in col_map and col_map['debit'] < len(row):
            debit = clean_amount(row.iloc[col_map['debit']])
        if 'credit' in col_map and col_map['credit'] < len(row):
            credit = clean_amount(row.iloc[col_map['credit']])
        
        if date_val:
            events.append(('date', date_val, debit, credit, idx))
        elif desc_text:
            # Check if this is a real description (starts with known prefix) or bank reference junk
            is_real_desc = any(desc_text.upper().startswith(prefix) for prefix in desc_prefix_patterns)
            if is_real_desc:
                events.append(('desc', desc_text, idx))
            # else: it's bank reference text, skip it
    
    # Now match: each 'desc' event should be followed by a 'date' event
    for i, event in enumerate(events):
        if event[0] == 'desc':
            desc_text = event[1]
            # Look for the next 'date' event
            for j in range(i + 1, len(events)):
                if events[j][0] == 'date':
                    date_val = events[j][1]
                    debit = events[j][2]
                    credit = events[j][3]
                    
                    if debit > 0 or credit > 0:
                        transactions.append({
                            'Date': date_val,
                            'Description': desc_text,
                            'Debit': debit,
                            'Credit': credit,
                        })
                    break
                elif events[j][0] == 'desc':
                    # Next event is another description, not a date — skip
                    break
    
    return transactions

def load_pdf_with_pdfplumber(filepath):
    """Parse PDF bank statement using pdfplumber (original method)"""
    transactions = []
    
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            
            for table in tables:
                if not table or len(table) < 2:
                    continue
                
                # Find header row
                header_idx = -1
                col_map = {}
                
                for row_idx, row in enumerate(table):
                    if not row:
                        continue
                    row_lower = [str(cell).lower() if cell else '' for cell in row]
                    row_str = ' '.join(row_lower)
                    
                    # Check if this looks like a header
                    if any(word in row_str for word in ['date', 'transaction', 'particulars', 'description']):
                        header_idx = row_idx
                        for i, col in enumerate(row_lower):
                            # Handle merged headers like "transaction datecheque number"
                            if 'date' in col and ('cheque' in col or 'chq' in col):
                                col_map['date'] = i
                                continue
                            if 'date' in col and 'date' not in col_map:
                                col_map['date'] = i
                            elif any(w in col for w in ['desc', 'narr', 'particular', 'remark']):
                                col_map['desc'] = i
                            elif 'transaction' in col and 'date' not in col:
                                col_map['desc'] = i
                            elif 'withdrawal' in col or 'debit' in col:
                                col_map['debit'] = i
                            elif 'deposit' in col or 'credit' in col:
                                col_map['credit'] = i
                            elif 'cheque' in col or 'chq' in col:
                                col_map['cheque'] = i
                        
                        # If columns are merged, detect from data rows
                        if 'date' not in col_map:
                            for di in range(row_idx + 1, min(row_idx + 3, len(table))):
                                data_row = table[di]
                                if not data_row:
                                    continue
                                for i, cell in enumerate(data_row):
                                    cell_str = str(cell).strip() if cell else ''
                                    if re.match(r'\d{2}[-/]\d{2}[-/]\d{2,4}', cell_str) and 'date' not in col_map:
                                        col_map['date'] = i
                                    elif cell_str and len(cell_str) > 5 and not cell_str.replace(',','').replace('.','').replace('-','').isdigit() and 'desc' not in col_map:
                                        col_map['desc'] = i
                                if 'date' in col_map:
                                    break
                        
                        # Auto-detect debit/credit from header if merged
                        if 'debit' not in col_map or 'credit' not in col_map:
                            for i, col in enumerate(row_lower):
                                if i in col_map.values():
                                    continue
                                if ('withdrawal' in col or 'debit' in col) and 'debit' not in col_map:
                                    col_map['debit'] = i
                                elif ('deposit' in col or 'credit' in col) and 'credit' not in col_map:
                                    col_map['credit'] = i
                        break
                
                # If no header found, try to detect from data
                if header_idx == -1:
                    continue
                
                # Process data rows
                for row_idx in range(header_idx + 1, len(table)):
                    row = table[row_idx]
                    if not row or all(not cell for cell in row):
                        continue
                    
                    # Get date
                    date_col = col_map.get('date', 0)
                    date_str = str(row[date_col]) if date_col < len(row) and row[date_col] else ''
                    
                    # Try different date formats
                    date_val = None
                    for date_pattern, date_format in [
                        (r'\d{2}/\d{2}/\d{4}', '%d/%m/%Y'),
                        (r'\d{2}-\d{2}-\d{4}', '%d-%m-%Y'),
                        (r'\d{4}-\d{2}-\d{2}', '%Y-%m-%d'),
                        (r'\d{2}/\d{2}/\d{2}', '%d/%m/%y'),
                        (r'\d{2}-[A-Za-z]{3}-\d{4}', '%d-%b-%Y'),
                        (r'\d{2}-[A-Za-z]{3}-\d{2}', '%d-%b-%y'),
                    ]:
                        if re.match(date_pattern, date_str.strip()):
                            try:
                                date_val = pd.to_datetime(date_str.strip(), format=date_format)
                                break
                            except:
                                continue
                    
                    if not date_val:
                        continue
                    
                    # Get description - combine remarks and other text fields
                    desc = ''
                    if 'desc' in col_map and col_map['desc'] < len(row):
                        desc = str(row[col_map['desc']]) if row[col_map['desc']] else ''
                    
                    # If description is empty, try to find text in other columns
                    if not desc or desc == 'None':
                        for i, cell in enumerate(row):
                            if cell and i != date_col and not str(cell).replace(',', '').replace('.', '').replace('-', '').isdigit():
                                if len(str(cell)) > 5:  # Likely description
                                    desc = str(cell)
                                    break
                    
                    if not desc or desc == 'None':
                        continue
                    
                    # Get debit/credit amounts
                    debit, credit = 0.0, 0.0
                    
                    if 'debit' in col_map and col_map['debit'] < len(row):
                        debit = clean_amount(row[col_map['debit']])
                    if 'credit' in col_map and col_map['credit'] < len(row):
                        credit = clean_amount(row[col_map['credit']])
                    
                    # Skip if no transaction amount
                    if debit == 0 and credit == 0:
                        continue
                    
                    transactions.append({
                        'Date': date_val,
                        'Description': desc,
                        'Debit': debit,
                        'Credit': credit,
                    })
    
    if not transactions:
        raise ValueError("No valid transactions found in PDF. Make sure it's a bank statement with transaction tables.")
    
    df = pd.DataFrame(transactions)
    return df

def load_file(filepath):
    """Load CSV or PDF file"""
    if filepath.lower().endswith('.pdf'):
        return load_pdf(filepath)
    else:
        return load_csv(filepath)

def categorize_transaction(desc, amount, user_mappings):
    desc_upper = desc.upper()
    name = extract_name(desc)
    
    # Skip refunds - they should not be categorized as expenses
    if 'RFND' in desc_upper or 'REFUND' in desc_upper or 'REVERSAL' in desc_upper:
        return 'Others', name
    
    if name and name in user_mappings:
        return user_mappings[name], name
    
    # Extract the primary merchant name from UPI descriptions
    # Format: "BANK/ref.../UPI/MerchantName/upiid@bank/remarks/BANK"
    # We want just the merchant name part
    primary_merchant = ''
    upi_parts = desc_upper.split('UPI/')
    if len(upi_parts) > 1:
        # Get the first UPI merchant (e.g., "SWIGGY/swiggy@icic/Payment fo/ICICI")
        merchant_part = upi_parts[1]
        # The merchant name is before the first '/'
        primary_merchant = merchant_part.split('/')[0].strip()
    
    # Also check the text before UPI (e.g., "Pay/AIRTEL PAY/...")
    pre_upi = desc_upper.split('UPI/')[0] if 'UPI/' in desc_upper else desc_upper
    
    # Try matching pre-UPI text FIRST for known merchants
    # (e.g., "Pay/AIRTEL PAY/ref..." — AIRTEL PAY is the real merchant)
    pre_upi_match = None
    pre_parts = pre_upi.split('/')
    for part in pre_parts:
        part = part.strip()
        # Skip short parts, pure numbers, and long hex/ref strings
        if len(part) < 3 or re.match(r'^[\dA-F]{10,}', part) or re.match(r'^[A-Z0-9]{20,}$', part):
            continue
        for keyword, category in GLOBAL_RULES.items():
            if keyword in part:
                pre_upi_match = (category, name)
                break
        if pre_upi_match:
            break
    
    # If pre-UPI has a known merchant AND it's different from the UPI merchant,
    # prefer pre-UPI (the UPI part might be spillover from adjacent rows)
    if pre_upi_match and primary_merchant:
        # Check if primary_merchant also matches a rule
        upi_match = False
        for keyword in GLOBAL_RULES:
            if keyword in primary_merchant:
                upi_match = True
                break
        # If both match, prefer pre-UPI match (it's the actual transaction source)
        if upi_match:
            return pre_upi_match
        else:
            return pre_upi_match
    elif pre_upi_match:
        return pre_upi_match
    
    # Then try matching primary merchant name from UPI
    if primary_merchant:
        for keyword, category in GLOBAL_RULES.items():
            if keyword in primary_merchant:
                return category, name
    
    # Try matching pre-UPI text (e.g., "AIRTEL PAY" in "Pay/AIRTEL PAY/...")
    # But limit to meaningful parts (skip reference numbers)
    pre_parts = pre_upi.split('/')
    for part in pre_parts:
        part = part.strip()
        if len(part) > 2 and not re.match(r'^[A-Z0-9]{20,}$', part):  # Skip ref numbers
            for keyword, category in GLOBAL_RULES.items():
                if keyword in part:
                    return category, name
    
    # Fallback: try matching short descriptions (non-UPI)
    if len(upi_parts) <= 1:
        for keyword, category in GLOBAL_RULES.items():
            if keyword in desc_upper[:100]:
                return category, name
    
    if 'WDL TFR UPI/DR' in desc_upper and 20 <= amount <= 150:
        return 'Transport', name
    
    return None, name

def process_data(data_file=None):
    # Default to uploaded file if exists, then phonepe.csv
    if data_file is None:
        # Check for PDF first, then CSV
        uploaded_pdf = os.path.join(UPLOAD_FOLDER, 'data.pdf')
        uploaded_csv = os.path.join(UPLOAD_FOLDER, 'data.csv')
        if os.path.exists(uploaded_pdf):
            data_file = uploaded_pdf
        elif os.path.exists(uploaded_csv):
            data_file = uploaded_csv
        else:
            data_file = 'phonepe.csv'
    if not os.path.exists(data_file):
        return None
    user_mappings = load_user_mappings()
    df = load_file(data_file)
    
    transactions = []
    uncategorized = []
    credits = []
    
    # Find the largest credit - likely salary
    all_credits = df[df['Credit'] > 0]['Credit'].tolist()
    max_credit = max(all_credits) if all_credits else 0
    # Salary threshold: if max credit is > 20000, treat it as salary, otherwise no salary
    salary_threshold = max_credit * 0.5 if max_credit > 20000 else max_credit + 1
    
    for idx, row in df.iterrows():
        name = extract_name(row['Description'])
        
        if row['Credit'] > 0 and row['Credit'] < salary_threshold:
            credits.append({
                'date': row['Date'].strftime('%d %b'),
                'name': name,
                'amount': row['Credit']
            })
        
        if row['Debit'] > 0:
            category, name = categorize_transaction(row['Description'], row['Debit'], user_mappings)
            txn = {
                'date': row['Date'].strftime('%d %b'),
                'amount': row['Debit'],
                'name': name,
                'category': category or 'Others'
            }
            transactions.append(txn)
            if not category:
                uncategorized.append(txn)
    
    salary = df[df['Credit'] >= salary_threshold]['Credit'].sum()
    from_others = sum(c['amount'] for c in credits)
    total_spent = sum(t['amount'] for t in transactions)
    
    # Category summary
    from collections import defaultdict
    cat_totals = defaultdict(float)
    for t in transactions:
        cat_totals[t['category']] += t['amount']
    
    categories = []
    for cat, amount in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True):
        categories.append({
            'name': cat,
            'amount': amount,
            'pct': (amount / total_spent * 100) if total_spent > 0 else 0
        })
    
    return {
        'transactions': transactions,
        'uncategorized': uncategorized,
        'credits': credits,
        'categories': categories,
        'salary': salary,
        'total_spent': total_spent,
        'from_others': from_others,
        'overspent': max(0, total_spent - salary),
        'balance': from_others - (total_spent - salary),
        'period': 'Jan 28 - Feb 22, 2026'
    }

@app.route('/')
def dashboard():
    # Check for uploaded file - try PDF first, then CSV, then default
    uploaded_pdf = os.path.join(UPLOAD_FOLDER, 'data.pdf')
    uploaded_csv = os.path.join(UPLOAD_FOLDER, 'data.csv')
    
    if os.path.exists(uploaded_pdf):
        data_file = uploaded_pdf
    elif os.path.exists(uploaded_csv):
        data_file = uploaded_csv
    elif os.path.exists('phonepe.csv'):
        data_file = 'phonepe.csv'
    else:
        return redirect(url_for('upload'))
    
    try:
        data = process_data(data_file)
    except Exception as e:
        print(f"Error processing file: {e}")
        return redirect(url_for('upload'))
    
    # If no data, show upload page
    if data is None:
        return redirect(url_for('upload'))
    
    # Build categories HTML
    categories_html = ""
    for cat in data['categories']:
        categories_html += f'''
            <div class="category-item">
                <div><span class="name">{cat['name']}</span></div>
                <div>
                    <span class="amount">₹{cat['amount']:,.0f}</span>
                    <span style="color: #888; font-size: 0.8em;">({cat['pct']:.1f}%)</span>
                </div>
            </div>
        '''
    
    # Build credits HTML
    credits_html = ""
    for c in data['credits']:
        credits_html += f'''
            <div class="credit-item">
                <span>{c['date']} - {c['name']}</span>
                <span class="amount">+₹{c['amount']:,.0f}</span>
            </div>
        '''
    
    # Build uncategorized HTML
    uncategorized_html = ""
    if data['uncategorized']:
        options = ''.join([f'<option value="{cat}">{cat}</option>' for cat in CATEGORIES])
        rows = ""
        for t in data['uncategorized']:
            rows += f'''
                <tr>
                    <td>{t['date']}</td>
                    <td class="amount">₹{t['amount']:,.0f}</td>
                    <td>{t['name']}</td>
                    <td>
                        <select name="cat_{t['name']}">
                            <option value="">-- Select --</option>
                            {options}
                        </select>
                    </td>
                </tr>
            '''
        uncategorized_html = f'''
        <div class="card uncategorized">
            <h2>⚠️ Uncategorized Transactions ({len(data['uncategorized'])})</h2>
            <p style="margin-bottom: 15px;">Select a category for each transaction:</p>
            <form method="POST" action="/categorize">
            <table>
                <tr><th>Date</th><th>Amount</th><th>To</th><th>Category</th></tr>
                {rows}
            </table>
            <br>
            <button type="submit">Save Categories</button>
            </form>
        </div>
        '''
    
    html = f'''
<!DOCTYPE html>
<html>
<head>
    <title>Expense Tracker</title>
    {BASE_STYLE}
</head>
<body>
    <div class="container">
        <h1>💰 Expense Tracker</h1>
        
        <div class="nav">
            <a href="/">Dashboard</a>
            <a href="/transactions">All Transactions</a>
            <a href="/mappings">Saved Mappings</a>
            <a href="/upload">Upload New CSV</a>
        </div>
        
        <div class="card">
            <h2>📊 Summary ({data['period']})</h2>
            <div class="summary-grid">
                <div class="summary-item salary">
                    <div class="label">Salary</div>
                    <div class="value">₹{data['salary']:,.0f}</div>
                </div>
                <div class="summary-item spent">
                    <div class="label">Total Spent</div>
                    <div class="value">₹{data['total_spent']:,.0f}</div>
                </div>
                <div class="summary-item">
                    <div class="label">Overspent</div>
                    <div class="value">₹{data['overspent']:,.0f}</div>
                </div>
                <div class="summary-item">
                    <div class="label">From Others</div>
                    <div class="value">₹{data['from_others']:,.0f}</div>
                </div>
                <div class="summary-item balance">
                    <div class="label">Balance</div>
                    <div class="value">₹{data['balance']:,.0f}</div>
                </div>
            </div>
        </div>
        
        <div class="card">
            <h2>📁 Spending by Category</h2>
            <div class="category-list">
                {categories_html}
            </div>
        </div>
        
        <div class="card credits-section">
            <h2>💵 Money Received from Others</h2>
            {credits_html}
            <div class="credit-item" style="background: #c8e6c9; font-weight: bold;">
                <span>Total</span>
                <span class="amount">+₹{data['from_others']:,.0f}</span>
            </div>
        </div>
        
        {uncategorized_html}
    </div>
</body>
</html>
    '''
    return html

@app.route('/transactions')
def transactions():
    data = process_data()
    
    rows = ""
    for i, t in enumerate(sorted(data['transactions'], key=lambda x: x['date']), 1):
        options = ''.join([f'<option value="{c}" {"selected" if c == t["category"] else ""}>{c}</option>' for c in CATEGORIES])
        rows += f'''
            <tr>
                <td>{i}</td>
                <td>{t['date']}</td>
                <td class="amount">₹{t['amount']:,.0f}</td>
                <td>
                    <form method="POST" action="/update_mapping" style="display: inline;">
                        <input type="hidden" name="name" value="{t['name']}">
                        <input type="hidden" name="from" value="transactions">
                        <select name="category" onchange="this.form.submit()">
                            {options}
                        </select>
                    </form>
                </td>
                <td>{t['name']}</td>
            </tr>
        '''
    
    html = f'''
<!DOCTYPE html>
<html>
<head>
    <title>Expense Tracker - Transactions</title>
    {BASE_STYLE}
</head>
<body>
    <div class="container">
        <h1>💰 Expense Tracker</h1>
        
        <div class="nav">
            <a href="/">Dashboard</a>
            <a href="/transactions">All Transactions</a>
            <a href="/mappings">Saved Mappings</a>
            <a href="/upload">Upload New CSV</a>
        </div>
        
        <div class="card">
            <h2>📋 All Transactions ({len(data['transactions'])})</h2>
            <table>
                <tr><th>#</th><th>Date</th><th>Amount</th><th>Category</th><th>Paid To</th></tr>
                {rows}
            </table>
            <div style="margin-top: 15px; font-weight: bold; text-align: right;">
                Total: ₹{data['total_spent']:,.0f}
            </div>
        </div>
    </div>
</body>
</html>
    '''
    return html

@app.route('/mappings')
def mappings():
    user_mappings = load_user_mappings()
    
    rows = ""
    for i, (name, cat) in enumerate(user_mappings.items(), 1):
        options = ''.join([f'<option value="{c}" {"selected" if c == cat else ""}>{c}</option>' for c in CATEGORIES])
        rows += f'''
            <tr>
                <td>{i}</td>
                <td>{name}</td>
                <td>
                    <form method="POST" action="/update_mapping" style="display: inline;">
                        <input type="hidden" name="name" value="{name}">
                        <select name="category" onchange="this.form.submit()">
                            {options}
                        </select>
                    </form>
                </td>
                <td><a href="/delete_mapping/{name}" style="color: red;">Delete</a></td>
            </tr>
        '''
    
    html = f'''
<!DOCTYPE html>
<html>
<head>
    <title>Expense Tracker - Mappings</title>
    {BASE_STYLE}
</head>
<body>
    <div class="container">
        <h1>💰 Expense Tracker</h1>
        
        <div class="nav">
            <a href="/">Dashboard</a>
            <a href="/transactions">All Transactions</a>
            <a href="/mappings">Saved Mappings</a>
            <a href="/upload">Upload New CSV</a>
        </div>
        
        <div class="card">
            <h2>🔧 Saved Mappings ({len(user_mappings)})</h2>
            <p style="margin-bottom: 15px;">Change category using the dropdown, or delete a mapping:</p>
            <table>
                <tr><th>#</th><th>Name</th><th>Category</th><th>Action</th></tr>
                {rows}
            </table>
        </div>
    </div>
</body>
</html>
    '''
    return html

@app.route('/update_mapping', methods=['POST'])
def update_mapping():
    name = request.form.get('name')
    category = request.form.get('category')
    from_page = request.form.get('from', 'mappings')
    if name and category:
        user_mappings = load_user_mappings()
        user_mappings[name] = category
        save_user_mappings(user_mappings)
    if from_page == 'transactions':
        return redirect(url_for('transactions'))
    return redirect(url_for('mappings'))

@app.route('/delete_mapping/<name>')
def delete_mapping(name):
    user_mappings = load_user_mappings()
    if name in user_mappings:
        del user_mappings[name]
        save_user_mappings(user_mappings)
    return redirect(url_for('mappings'))

@app.route('/categorize', methods=['POST'])
def categorize():
    user_mappings = load_user_mappings()
    for key, value in request.form.items():
        if key.startswith('cat_') and value:
            name = key[4:]  # Remove 'cat_' prefix
            user_mappings[name] = value
    save_user_mappings(user_mappings)
    return redirect(url_for('dashboard'))

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        if 'file' not in request.files:
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            return redirect(request.url)
        
        filename = file.filename.lower()
        if filename.endswith('.csv'):
            filepath = os.path.join(UPLOAD_FOLDER, 'data.csv')
            # Remove old PDF if exists
            old_pdf = os.path.join(UPLOAD_FOLDER, 'data.pdf')
            if os.path.exists(old_pdf):
                os.remove(old_pdf)
        elif filename.endswith('.pdf'):
            filepath = os.path.join(UPLOAD_FOLDER, 'data.pdf')
            # Remove old CSV if exists
            old_csv = os.path.join(UPLOAD_FOLDER, 'data.csv')
            if os.path.exists(old_csv):
                os.remove(old_csv)
        else:
            return redirect(request.url)
        
        file.save(filepath)
        try:
            process_data(filepath)  # Test if it parses
            return redirect(url_for('dashboard'))
        except Exception as e:
            error_msg = str(e)
            file_type = "PDF" if filename.endswith('.pdf') else "CSV"
            return f'''
<!DOCTYPE html>
<html>
<head><title>Error</title>{BASE_STYLE}</head>
<body>
<div class="container">
    <h1>💰 Expense Tracker</h1>
    <div class="card" style="border: 2px solid red;">
        <h2>❌ Error Processing {file_type}</h2>
        <p style="color: red;">{error_msg}</p>
        <p>Please check your file format and try again.</p>
        <br><a href="/upload"><button>Try Again</button></a>
    </div>
</div>
</body>
</html>'''
    
    html = f'''
<!DOCTYPE html>
<html>
<head>
    <title>Expense Tracker - Upload</title>
    {BASE_STYLE}
    <style>
        .upload-box {{
            border: 3px dashed #667eea;
            border-radius: 15px;
            padding: 50px;
            text-align: center;
            background: #f8f9ff;
            margin: 20px 0;
        }}
        .upload-box:hover {{ background: #eef0ff; }}
        input[type="file"] {{ margin: 20px 0; }}
        .step {{ background: #f0f0f0; padding: 15px; margin: 10px 0; border-radius: 8px; }}
        .step-num {{ background: #667eea; color: white; padding: 5px 12px; border-radius: 50%; margin-right: 10px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>💰 Expense Tracker</h1>
        
        <div class="card">
            <h2>📤 Upload Your Bank Statement</h2>
            <p>Upload your bank statement CSV or PDF to analyze your expenses.</p>
            
            <form method="POST" enctype="multipart/form-data">
                <div class="upload-box">
                    <p style="font-size: 3em;">📁</p>
                    <p><strong>Choose a CSV or PDF file</strong></p>
                    <input type="file" name="file" accept=".csv,.pdf" required>
                    <br><br>
                    <button type="submit">Upload & Analyze</button>
                </div>
            </form>
        </div>
        
        <div class="card">
            <h2>📱 How to Get Your Statement</h2>
            
            <div class="step">
                <span class="step-num">1</span>
                <strong>PhonePe:</strong> Open app → History → Download Statement → CSV
            </div>
            
            <div class="step">
                <span class="step-num">2</span>
                <strong>Google Pay:</strong> Profile → See all activity → Export transactions
            </div>
            
            <div class="step">
                <span class="step-num">3</span>
                <strong>Bank Apps:</strong> Login → Statement → Download CSV or PDF
            </div>
            
            <div class="step">
                <span class="step-num">4</span>
                <strong>Net Banking:</strong> Login → Account Statement → Download PDF
            </div>
        </div>
        
        <div class="card">
            <h2>📋 Supported Formats</h2>
            <p>The app auto-detects most formats!</p>
            
            <h3 style="margin-top: 20px; color: #667eea;">📄 CSV Files</h3>
            <ul style="margin: 15px 0; padding-left: 20px;">
                <li><strong>Date</strong> - DD/MM/YYYY or DD-MM-YYYY or YYYY-MM-DD</li>
                <li><strong>Description</strong> - Transaction details (who you paid)</li>
                <li><strong>Amount</strong> - Debit/Credit columns or single amount with type</li>
            </ul>
            
            <h3 style="margin-top: 20px; color: #667eea;">📑 PDF Bank Statements</h3>
            <ul style="margin: 15px 0; padding-left: 20px;">
                <li>Works with most bank statement PDFs that have tables</li>
                <li>Auto-detects columns: Transaction Date, Remarks, Withdrawal, Deposit</li>
                <li>Supports various date formats: DD/MM/YYYY, DD-MMM-YYYY, etc.</li>
            </ul>
            
            <p><strong>Example CSV format:</strong></p>
            <pre style="background: #f5f5f5; padding: 15px; border-radius: 8px; overflow-x: auto; font-size: 0.85em;">
Date,Description,Debit,Credit,Balance
28/01/2026,UPI-SWIGGY-Payment,450,,10000
28/01/2026,UPI-SALARY-Received,,50000,60000</pre>
            
            <p style="margin-top: 15px;">
                <a href="/sample_statement.csv" download>📥 Download sample CSV</a> to see the format
            </p>
        </div>
    </div>
</body>
</html>
    '''
    return html

@app.route('/sample_statement.csv')
def download_sample():
    sample_path = 'sample_statement.csv'
    if os.path.exists(sample_path):
        return send_file(sample_path, as_attachment=True)
    return "Sample file not found", 404

if __name__ == '__main__':
    print("\n" + "="*50)
    print("   EXPENSE TRACKER WEB APP")
    print("   Open in browser: http://127.0.0.1:5000")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)
