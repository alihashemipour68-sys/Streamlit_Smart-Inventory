# app.py
import streamlit as st
import pandas as pd
import src.db_manager as db_manager
import src.models as models

# مقداردهی اولیه دیتابیس
db_manager.init_db()

st.set_page_config(page_title="Telecom Inventory System", layout="wide")
st.title("🏗️ Telecom Infrastructure & Network Inventory Dashboard")

# سایدبار و دکمه پشتیبان‌گیری
st.sidebar.markdown("### 🛡️ System Administration")
if st.sidebar.button("📦 Backup Database"):
    success, msg = db_manager.backup_database()
    if success:
        st.sidebar.success(f"Backup created:\n{msg}")
    else:
        st.sidebar.error(f"Backup failed: {msg}")

st.sidebar.markdown("---")

# منوی ناوبری
menu = st.sidebar.selectbox(
    "Select Option",
    ("Dashboard & Overview", "Add New Asset", "Manage Stock (IN/OUT)", "Remove Asset")
)

# ----------------- بخش اول: داشبورد اصلی -----------------
if menu == "Dashboard & Overview":
    st.subheader("📊 Network Warehouse Metrics & Stock Status")
    
    raw_products = db_manager.get_all_products()
    product_objects = []
    total_value = 0
    low_stock_count = 0
    
    for row in raw_products:
        prod = models.Product(
            product_id=row[0], name=row[1], serial_number=row[2], category=row[3],
            quantity=row[4], buy_price=row[5], sell_price=row[6], reorder_level=row[7]
        )
        product_objects.append(prod)
        total_value += prod.calculate_value()
        if prod.is_low_stock():
            low_stock_count += 1

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Unique Models", len(product_objects))
    col2.metric("Total Inventory Value", f"${round(total_value, 2)}")
    if low_stock_count > 0:
        col3.metric("🚨 Critical Reorder Alerts", low_stock_count, delta=f"{low_stock_count} items low", delta_color="inverse")
    else:
        col3.metric("🚨 Critical Reorder Alerts", "0 (Healthy)")

    st.markdown("---")
    
    st.write("### Current Stock Inventory")
    if not product_objects:
        st.info("No equipment registered yet.")
    else:
        table_data = []
        for p in product_objects:
            status = "🔴 Low Stock" if p.is_low_stock() else "🟢 Healthy"
            table_data.append([p.product_id, p.name, p.serial_number, p.category, p.quantity, p.buy_price, p.sell_price, status])
            
        column_names = ["ID", "Equipment Name", "Serial / Part No", "Category", "Quantity", "Buy Price", "Sell Price", "Status"]
        df = pd.DataFrame(table_data, columns=column_names)
        
        # کد جدید و استاندارد
        st.dataframe(df, width="stretch")
        
        # خروجی فایل برای اکسل
        st.markdown("### 📥 Export Reports")
        csv_data = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📊 Download Inventory as CSV (Excel)",
            data=csv_data,
            file_name='telecom_inventory_report.csv',
            mime='text/csv',
        )

# ----------------- بخش دوم: ثبت قطعه جدید -----------------
elif menu == "Add New Asset":
    st.subheader("➕ Register New Telecom Asset")
    
    with st.form("add_asset_form", clear_on_submit=True):
        name = st.text_input("Equipment Model/Name (e.g., Cisco 2960, Huawei MA5620):")
        serial_number = st.text_input("Serial Number / Batch Code:")
        
        category = st.selectbox("Category:", (
            "Network Equipment (Switches, Routers, SFPs)",
            "Transmission Systems (DWDM, SDH, MUX)",
            "Radio & Wireless (Microwave, Wireless Links, Walkie-Talkies)",
            "Servers & IT Hardware (Servers, Storage, PCs, UPS)",
            "Cabling & Infrastructure (Fiber Optic, LAN Cables, Patch Panels)",
            "Consumables & Tools"
        ))
        
        item_status = st.selectbox("Initial Condition/Status:", ("New (In Box)", "Used (Healthy)", "Faulty (Needs Repair)"))
        
        col1, col2 = st.columns(2)
        quantity = col1.number_input("Initial Quantity:", min_value=0.0, step=1.0, value=1.0)
        reorder_level = col2.number_input("Minimum Alert Level:", min_value=0.0, step=1.0, value=2.0)
        
        buy_price = col1.number_input("Unit Purchase Price ($):", min_value=0.0, step=0.5)
        sell_price = col2.number_input("Asset Valuation / Cost ($):", min_value=0.0, step=0.5)
        
        submit_btn = st.form_submit_button("Save Asset to Database")
        
        if submit_btn:
            if name.strip() == "":
                st.error("Equipment name cannot be empty!")
            else:
                db_manager.add_product(name, serial_number, category, quantity, buy_price, sell_price, reorder_level, item_status)
                st.success(f"✅ Asset '{name}' successfully added with status '{item_status}'!")

# ----------------- بخش سوم: مدیریت ورود و خروج -----------------
elif menu == "Manage Stock (IN/OUT)":
    st.subheader("🔄 Stock Inflow & Outflow Management")
    
    raw_products = db_manager.get_all_products()
    
    if not raw_products:
        st.warning("No assets registered. Please add assets first.")
    else:
        product_options = {f"{row[1]} [SN: {row[2]}] (Available: {row[4]})": row[0] for row in raw_products}
        selected_product_text = st.selectbox("Select Asset:", list(product_options.keys()))
        product_id = product_options[selected_product_text]
        
        transaction_type = st.radio("Operation:", ("IN (Return to Stock / New Purchase)", "OUT (Dispatch to Site / Project)"))
        type_code = "IN" if "IN" in transaction_type else "OUT"
        
        amount = st.number_input("Quantity:", min_value=1.0, step=1.0)
        item_status = st.selectbox("Current Equipment Condition:", ("New", "Used (Healthy)", "Faulty"))
        
        destination_site = st.text_input("Destination Site / Project Name / Center:", value="Main Warehouse")
        
        if st.button("Submit Ledger Entry"):
            success, message = db_manager.update_stock(product_id, amount, type_code, item_status, destination_site)
            if success:
                st.success(message)
                # st.rerun()
            else:
                st.error(message)

# ----------------- بخش چهارم: حذف مدل کالا -----------------
elif menu == "Remove Asset":
    st.subheader("🗑️ Remove Asset Model from System")
    
    raw_products = db_manager.get_all_products()
    if not raw_products:
        st.info("No assets available.")
    else:
        product_options = {f"ID: {row[0]} | {row[1]} [SN: {row[2]}]": row[0] for row in raw_products}
        selected_product_text = st.selectbox("Select Model to Delete:", list(product_options.keys()))
        product_id = product_options[selected_product_text]
        
        confirm_delete = st.checkbox("I confirm that I want to wipe this asset and its transaction history.")
        if st.button("Delete Asset Permanent"):
            if confirm_delete:
                db_manager.delete_product(product_id)
                st.success("🗑️ Asset successfully purged.")
                # st.rerun()
            else:
                st.error("Please check the confirmation box.")