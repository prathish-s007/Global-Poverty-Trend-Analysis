import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Global Poverty Trend Analysis", layout="wide")
st.title("🌍 Global Poverty Trend Analysis")

st.markdown("""
This application allows you to analyze global poverty trends. 
Upload a dataset containing poverty metrics (e.g., poverty rate, headcount) over time for various countries.
""")

uploaded_file = st.file_uploader("Upload your poverty data (CSV or Excel)", type=["csv", "xlsx"])

if uploaded_file:
    try:
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
            
        if df.empty:
            st.error("❌ The uploaded file is empty.")
            st.stop()
            
        st.success("✅ Data loaded successfully!")
        
        # Display dataset preview
        with st.expander("Preview Raw Data"):
            st.dataframe(df.head())

        # Column mapping
        st.subheader("⚙️ Configure Data Columns")
        st.info("Please select the columns that correspond to the following categories:")
        
        columns = df.columns.tolist()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            country_col = st.selectbox("Country/Region Column", options=columns, index=0 if len(columns) > 0 else None)
        with col2:
            year_col = st.selectbox("Year Column", options=columns, index=1 if len(columns) > 1 else None)
        with col3:
            poverty_col = st.selectbox("Poverty Metric Column (e.g., Poverty Rate %)", options=columns, index=2 if len(columns) > 2 else None)

        if country_col and year_col and poverty_col:
            # Clean data (remove NaNs in essential columns)
            df_clean = df.dropna(subset=[country_col, year_col, poverty_col]).copy()
            
            # Convert year to integer if possible
            try:
                df_clean[year_col] = pd.to_numeric(df_clean[year_col]).astype(int)
            except:
                pass # Leave as is if it can't be converted
                
            try:
                df_clean[poverty_col] = pd.to_numeric(df_clean[poverty_col])
            except:
                st.error(f"❌ The selected poverty metric column '{poverty_col}' must contain numeric data.")
                st.stop()

            # --- KEY METRICS ---
            st.markdown("---")
            st.subheader("📊 Key Metrics (Overall)")
            
            total_countries = df_clean[country_col].nunique()
            latest_year = df_clean[year_col].max()
            earliest_year = df_clean[year_col].min()
            
            latest_data = df_clean[df_clean[year_col] == latest_year]
            avg_poverty_latest = latest_data[poverty_col].mean()
            
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Total Countries/Regions", total_countries)
            m2.metric("Data Year Range", f"{earliest_year} - {latest_year}")
            m3.metric(f"Avg Poverty ({latest_year})", f"{avg_poverty_latest:.2f}" if pd.notna(avg_poverty_latest) else "N/A")
            
            # --- FILTERING ---
            st.markdown("---")
            st.subheader("🔍 Filter Data")
            
            available_countries = sorted(df_clean[country_col].unique().astype(str))
            selected_countries = st.multiselect(
                "Select Countries to Compare",
                options=available_countries,
                default=available_countries[:5] if len(available_countries) >= 5 else available_countries
            )
            
            # Ensure year is treated properly for slider
            min_year_val = df_clean[year_col].min()
            max_year_val = df_clean[year_col].max()
            
            if isinstance(min_year_val, (int, float, complex)) and not pd.isna(min_year_val):
                min_year = int(min_year_val)
                max_year = int(max_year_val)
                
                if min_year < max_year:
                    selected_years = st.slider("Select Year Range", min_value=min_year, max_value=max_year, value=(min_year, max_year))
                else:
                    selected_years = (min_year, max_year)
            else:
                st.warning("⚠️ Year column does not contain valid numeric years. Filtering by year range is disabled.")
                selected_years = (None, None)
                
            if selected_years[0] is not None and selected_years[1] is not None:
                filtered_df = df_clean[
                    (df_clean[country_col].astype(str).isin(selected_countries)) &
                    (df_clean[year_col] >= selected_years[0]) &
                    (df_clean[year_col] <= selected_years[1])
                ]
            else:
                filtered_df = df_clean[df_clean[country_col].astype(str).isin(selected_countries)]
            
            if filtered_df.empty:
                st.warning("⚠️ No data matches the selected filters.")
            else:
                # --- VISUALIZATIONS ---
                st.markdown("---")
                st.subheader("📈 Poverty Trends")
                
                # Line Chart (Trend over time)
                fig_line = px.line(
                    filtered_df,
                    x=year_col,
                    y=poverty_col,
                    color=country_col,
                    markers=True,
                    title="Poverty Trend Over Time",
                    labels={year_col: "Year", poverty_col: "Poverty Metric", country_col: "Country"}
                )
                st.plotly_chart(fig_line, use_container_width=True)
                
                c1, c2 = st.columns(2)
                
                with c1:
                    # Bar Chart (Comparison for latest selected year)
                    latest_selected_year = filtered_df[year_col].max()
                    bar_data = filtered_df[filtered_df[year_col] == latest_selected_year]
                    
                    if not bar_data.empty:
                        fig_bar = px.bar(
                            bar_data.sort_values(by=poverty_col, ascending=False),
                            x=country_col,
                            y=poverty_col,
                            color=country_col,
                            title=f"Poverty Comparison ({latest_selected_year})",
                            labels={country_col: "Country", poverty_col: "Poverty Metric"}
                        )
                        st.plotly_chart(fig_bar, use_container_width=True)
                    else:
                        st.info("Not enough data for bar chart comparison.")
                        
                with c2:
                    # Box Plot (Distribution)
                    fig_box = px.box(
                        filtered_df,
                        x=country_col,
                        y=poverty_col,
                        color=country_col,
                        title="Poverty Distribution by Country",
                        labels={country_col: "Country", poverty_col: "Poverty Metric"}
                    )
                    st.plotly_chart(fig_box, use_container_width=True)

                # --- DATA TABLE & DOWNLOAD ---
                st.markdown("---")
                st.subheader("📄 Filtered Data")
                st.dataframe(filtered_df, use_container_width=True)
                
                csv = filtered_df.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="⬇️ Download Filtered Data as CSV",
                    data=csv,
                    file_name="filtered_poverty_data.csv",
                    mime="text/csv",
                )
                
    except Exception as e:
        st.error(f"❌ Error processing file: {e}")

else:
    st.info("👆 Please upload a CSV or Excel file to begin your analysis.")