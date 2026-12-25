"""Streamlit entry point. Run the ASGI wrapper to include the API and public downloads."""
import streamlit as st
from app.views import (overview, restaurant, study, incident, monitoring, analyst, answers,
                       brand, sidebar)
from app.store import ROOT

st.set_page_config(page_title='Tomato Ads · Boost',page_icon='🍅',layout='wide',
                   initial_sidebar_state='auto')
st.html(ROOT/'app/dashboard.css')
brand()
views = {
    'overview':st.Page(overview,title='Ads overview',icon=':material/dashboard:',default=True),
    'restaurant':st.Page(restaurant,title='Restaurant view',icon=':material/storefront:',url_path='restaurant'),
    'analyst':st.Page(analyst,title='AI analyst',icon=':material/auto_awesome:',url_path='analyst'),
    'study':st.Page(study,title='Incrementality',icon=':material/monitoring:',url_path='study'),
    'incident':st.Page(incident,title='Week 21 review',icon=':material/troubleshoot:',url_path='incident'),
    'monitor':st.Page(monitoring,title='Planning & alerts',icon=':material/tune:',url_path='monitor'),
    'answers':st.Page(answers,title='15 answers',icon=':material/table_view:',url_path='answers')
}
selected=st.navigation({
    'Workspace':[views['overview'],views['restaurant'],views['analyst']],
    'Research':[views['study'],views['incident'],views['monitor'],views['answers']]
},expanded=True)
sidebar()
selected.run()
