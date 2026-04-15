import streamlit as st
import boto3
import pandas as pd
import os

# 1. Page Configuration
st.set_page_config(page_title="Disaster Watch MVP", layout="wide")
st.title("🌍 Multi-Cloud Disaster Early Warning System")
st.markdown("Powered by **AWS** (Data Engine) & **Azure** (Frontend Hosting)")

# 2. Connect to AWS DynamoDB securely
# Note: In production, these come from Azure Environment Variables
aws_access_key = os.environ.get('AWS_ACCESS_KEY_ID')
aws_secret_key = os.environ.get('AWS_SECRET_ACCESS_KEY')
aws_region = os.environ.get('AWS_DEFAULT_REGION', 'us-east-1')

@st.cache_data(ttl=600) # Cache data for 10 mins so we don't spam AWS
def load_data():
    try:
        dynamodb = boto3.resource(
            'dynamodb',
            region_name=aws_region,
            aws_access_key_id=aws_access_key,
            aws_secret_access_key=aws_secret_key
        )
        table = dynamodb.Table('Disasters-Processed')
        response = table.scan()
        
        if 'Items' not in response or not response['Items']:
            return pd.DataFrame()
            
        df = pd.DataFrame(response['Items'])
        
        # Clean up data types for the frontend
        df['latitude'] = pd.to_numeric(df['latitude'], errors='coerce')
        df['longitude'] = pd.to_numeric(df['longitude'], errors='coerce')
        df['risk_score'] = pd.to_numeric(df['risk_score'], errors='coerce')
        return df
    except Exception as e:
        st.error(f"Failed to connect to AWS: {e}")
        return pd.DataFrame()

df = load_data()

# 3. Build the Dashboard UI
if not df.empty:
    # Top Level Metrics
    col1, col2, col3 = st.columns(3)
    critical_count = len(df[df['risk_level'] == 'critical'])
    
    col1.metric("Total Active Disasters", len(df))
    col2.metric("🚨 Critical Alerts", critical_count)
    col3.metric("Data Sources", df['source'].nunique() if 'source' in df.columns else 1)

    st.markdown("---")

    # Map and Data split
    map_col, data_col = st.columns([2, 1])

    with map_col:
        st.subheader("Real-Time Disaster Map")
        # Streamlit has a built-in map that reads lat/lon columns automatically
        st.map(df[['latitude', 'longitude']].dropna(), zoom=1)

    with data_col:
        st.subheader("🚨 Critical Priority Feed")
        critical_df = df[df['risk_level'] == 'critical'].sort_values('risk_score', ascending=False)
        
        for _, row in critical_df.head(5).iterrows():
            st.error(f"**{row['risk_score']:.0f} | {row.get('event_type', 'Unknown')}**\n\n{row['title']}")

    # Raw Data Table
    st.subheader("Database Feed (AWS DynamoDB)")
    st.dataframe(df[['title', 'risk_score', 'risk_level', 'region', 'source']], use_container_width=True)
else:
    st.warning("No data found or connecting to AWS...")