"""
Script to clear Streamlit cache and reload the model
Run this if the model doesn't load in Streamlit
"""
import streamlit as st

# Clear all caches
st.cache_resource.clear()
st.cache_data.clear()

print("Streamlit cache cleared!")
print("Now restart Streamlit with: streamlit run app.py")

