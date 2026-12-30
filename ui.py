from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from energy_core import load_csv, calculate, daily_totals, report_html

ROOT = Path(__file__).parent
GOLD, BLUE = '#e8bf70', '#67bff1'

def run(demo=False):
    st.set_page_config(page_title='ZABATISSU | Energy Performance',page_icon='⚡',layout='wide')
    st.markdown('''<style>.stApp{background:#081421}.block-container{padding-top:2rem}h1,h2,h3{color:#f8e5bb!important}div[data-testid="stMetric"]{background:#10263a;border:1px solid #2b4660;padding:18px;border-radius:12px}div[data-testid="stMetricValue"]{color:#e8bf70}div[data-testid="stSidebar"]{background:#0c1d2e} .masthead{color:#e8bf70;letter-spacing:4px;font-size:13px}.sub{color:#b3c6da}</style>''',unsafe_allow_html=True)
    st.markdown('<div class="masthead">ZABATISSU • ENGINEERING INTELLIGENCE</div>',unsafe_allow_html=True)
    st.title('Energy Performance Intelligence')
    st.caption('Data Center Edition · v2.0 · Make energy data traceable, understandable and useful.')
    if demo:
        st.info('PUBLIC DEMO · Synthetic data only. CSV upload is available in the downloadable customer edition.')
    else:
        st.info('CUSTOMER EDITION · Run locally for your own CSV analysis. Demo data remains synthetic.')
    with st.sidebar:
        st.header('Analysis controls')
        dataset = st.selectbox('Dataset',['Synthetic 30-day demonstration'] + ([] if demo else ['Upload my CSV']))
        raw = (ROOT/'data/Synthetic_Demo_30_Days.csv').read_bytes()
        source = 'Synthetic_Demo_30_Days.csv'
        mode = 'SYNTHETIC DEMONSTRATION — NOT CUSTOMER RESULTS'
        if dataset == 'Upload my CSV':
            st.warning('Hosted Streamlit uploads go to the app server. Use the local customer edition for sensitive records.')
            file = st.file_uploader('Interval energy CSV',type=['csv'])
            if not file:
                st.info('Select a CSV file to begin. Demo figures are not substituted for missing uploads.')
                st.stop()
            raw = file.getvalue(); source=file.name
            mode = 'IMPORTED DATA — NOT INDEPENDENTLY VERIFIED'
        rate=st.number_input('Flat energy rate (USD/kWh)',min_value=0.0,value=0.10,step=0.01,format='%.3f')
        reduction=st.slider('Infrastructure reduction scenario (%)',0,100,10)
        threshold=st.number_input('Interval PUE investigation threshold',min_value=1.0,value=1.30,step=0.01)
        capex=st.number_input('Scenario implementation cost (USD)',min_value=0.0,value=0.0,step=100.0)
        st.caption('Assumptions, not verified savings. USD; flat-rate energy charges only.')
        st.divider()
        st.caption('© 2026 ZABATISSU | Jemael Nzihou')
        st.link_button('Professional portfolio','https://jemaelnzihou.github.io/Jemael-Nzihou-Portfolio/')
    try:
        data=load_csv(raw); m=calculate(data,rate,reduction,threshold,capex); daily=daily_totals(data)
    except ValueError as exc:
        st.error(str(exc));st.stop()
    st.caption(f'{mode} | {len(data):,} intervals | {m["hours"]:,.1f} observed hours')
    cols=st.columns(4)
    for col,label,key,form in zip(cols,['Period PUE','Facility energy','Infrastructure energy','Estimated energy charge'],['pue','facility_kwh','infrastructure_kwh','energy_charge'],['{:.3f}','{:,.0f} kWh','{:,.0f} kWh','${:,.2f}']):
        col.metric(label,form.format(m[key]))
    overview,quality,scenarios,evidence,export=st.tabs(['Performance','Data quality','Cost scenarios','Investigation register','Reports & guide'])
    def figure(title,ylabel):
        f=go.Figure();f.update_layout(title=title,template='plotly_dark',paper_bgcolor='#081421',plot_bgcolor='#10263a',height=360,margin=dict(l=20,r=20,t=55,b=25),legend=dict(orientation='h'),yaxis_title=ylabel,xaxis_title='UTC date');return f
    with overview:
        left,right=st.columns([1.5,1])
        f=figure('Daily energy profile','kWh')
        for field,name,color in [('facility_kwh','Facility',GOLD),('it_kwh','IT',BLUE)]:f.add_trace(go.Scatter(x=daily.index,y=daily[field],name=name,line=dict(color=color,width=3)))
        left.plotly_chart(f,width='stretch')
        p=figure('Daily PUE','Energy ratio');p.add_trace(go.Scatter(x=daily.index,y=daily.pue,name='PUE',line=dict(color=GOLD,width=3)));right.plotly_chart(p,width='stretch')
        a,b,c=st.columns(3);a.metric('IT energy',f'{m["it_kwh"]:,.0f} kWh');b.metric('Infrastructure share',f'{m["infrastructure_share"]:.1f}%');c.metric('Flagged intervals',m['flagged'])
        st.caption('Cross-midnight energy is allocated proportionally across UTC days, assuming uniform consumption within each interval. Partial days remain partial.')
    with quality:
        a,b,c=st.columns(3);a.metric('Observed coverage',f'{m["coverage"]:.2f}%');b.metric('Gap hours',f'{m["gap_hours"]:,.2f}');c.metric('Accepted intervals',f'{len(data):,}')
        st.write(f'**Start:** {m["start"]}  |  **End (exclusive):** {m["end"]}')
        checks=pd.DataFrame({'Structural check':['Required schema','UTC-aware calendar timestamps','Finite interval values','Positive IT energy and valid facility total','No duplicate starts','No overlapping intervals'], 'Result':['Passed']*6})
        st.dataframe(checks,hide_index=True,width='stretch')
        if m['gap_hours']>0:st.warning('Missing intervals remain missing. Totals exclude gaps; annualized values extrapolate observed hours only.')
        st.warning('Passing structural checks does not verify meter calibration, completeness, allocation, actual energy units or boundary accuracy.')
        st.dataframe(data.head(100),hide_index=True,width='stretch')
    with scenarios:
        st.subheader('What if supporting infrastructure used less energy?')
        a,b,c=st.columns(3);a.metric('Scenario energy reduction',f'{m["saved_kwh"]:,.0f} kWh');b.metric('Observed-period cost reduction',f'${m["period_savings"]:,.2f}');c.metric('Scenario PUE',f'{m["scenario_pue"]:.3f}')
        st.metric('Annualized scenario cost reduction',f'${m["annualized_savings"]:,.2f}')
        if m['simple_payback_years'] is not None:st.metric('Illustrative simple payback',f'{m["simple_payback_years"]:.2f} years')
        else:st.caption('Enter a positive implementation cost and use a positive savings scenario to show simple payback.')
        st.warning('Scenario only: fixed IT energy; annual projection uses 8,760 hours. It is not a normalized forecast or verified saving. It excludes demand charges, taxes, incremental operating costs, financing and discounted cash flow.')
    with evidence:
        st.subheader('Periods to investigate, not automatic diagnoses')
        flags=data[data.pue>threshold].copy()
        st.write(f'{len(flags):,} intervals exceed PUE {threshold:.2f}. Showing up to 200.')
        st.dataframe(flags.head(200),hide_index=True,width='stretch')
        st.markdown('1. Verify meter values and IT load.\n2. Compare weather, cooling mode and maintenance history.\n3. Assign an owner and collect evidence.\n4. Review findings with the facility team before action.\n5. Verify effectiveness after an approved intervention.')
        st.download_button('Download investigation register', flags.assign(owner='',hypothesis='',evidence_reference='',status='To investigate',effectiveness_check='').to_csv(index=False).encode(),file_name='ZABATISSU_Investigation_Register.csv',mime='text/csv')
    with export:
        st.subheader('Create a traceable desktop report')
        boundary=st.text_input('Meter boundary / facility alias',value='Illustrative data center' if demo else '',max_chars=300)
        notes=st.text_area('Observations and limitations',value='Synthetic data illustrates one 24-hour increase in supporting infrastructure consumption. No measured customer savings are claimed.' if mode.startswith('SYNTHETIC') else '',max_chars=5000)
        report=report_html(m,source,boundary,mode,notes)
        st.download_button('Download HTML report',report.encode(),file_name='ZABATISSU_Energy_Report.html',mime='text/html')
        metrics=pd.DataFrame([{'metric':'data_mode','value':mode}]+[{'metric':k,'value':v} for k,v in m.items()])
        st.download_button('Download metrics CSV',metrics.to_csv(index=False).encode(),file_name='ZABATISSU_Metrics.csv',mime='text/csv')
        st.download_button('Download interval results',data.to_csv(index=False).encode(),file_name='ZABATISSU_Interval_Results.csv',mime='text/csv')
        st.download_button('Download blank input template',(ROOT/'data/Input_Template.csv').read_bytes(),file_name='Input_Template.csv',mime='text/csv')
        with st.expander('CSV specification and privacy',expanded=False):
            st.code('timestamp,interval_hours,facility_kwh,it_kwh\n2026-01-01T00:00:00Z,1,1200,1000',language='text')
            st.write('Use interval START timestamps with UTC offsets; interval hours >0 and ≤24; IT >0; facility ≥ IT. One facility. Upload interval kWh, not cumulative counters or instantaneous kW. Rejects invalid rows, duplicates and overlaps. Maximum 20 MB / 100,000 rows.')
            st.write('Hosted Streamlit processes data on its server. This application does not intentionally write uploaded records to disk or cache. It is not a security or deletion guarantee. The downloadable local edition runs on your computer. The included standalone offline HTML alternative processes files in your browser.')
        with st.expander('Scope and methods'):
            st.write('Analytical decision support only. No live equipment controls, predictive AI, automated corrective-action closure, certified audit or regulatory compliance determination.')
            st.markdown('[DOE data center efficiency guide](https://www.energy.gov/sites/default/files/2024-07/best-practice-guide-data-center-design.pdf)')
        st.caption('The optional Initial Energy Data Review is a separate service, covering one facility and up to 30 days /10,000 rows, with a report and 30-minute discussion. Request a quote before sending operational records.')
