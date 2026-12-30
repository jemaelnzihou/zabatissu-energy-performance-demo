from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from energy_core import load_csv, calculate, daily_totals, report_html

ROOT = Path(__file__).parent
GOLD, BLUE = '#e8bf70', '#67bff1'

def run(demo=False):
    st.set_page_config(page_title='ZABATISSU | Energy Performance',page_icon='⚡',layout='wide')
    st.markdown("""<style>
    .stApp {background:#081421;color:#edf3fa}
    .stApp [data-testid="stHeader"] {background:#081421;color:#edf3fa}
    .stApp [data-testid="stMainBlockContainer"],.block-container {padding-top:5rem!important;padding-bottom:3rem;max-width:1450px}
    .stApp h1,.stApp h2,.stApp h3 {color:#f7dfac!important}
    .stApp h1 {font-size:clamp(1.85rem,3.6vw,3rem);line-height:1.18;padding-top:0.4rem}
    .stApp [data-testid="stMarkdownContainer"],.stApp [data-testid="stWidgetLabel"],.stApp [data-testid="stMetricLabel"] {color:#dce7f4!important}
    .stApp [data-testid="stCaptionContainer"] {color:#b8cce0!important}
    .stApp [data-testid="stMetric"] {background:#10263a;border:1px solid #35506b;border-radius:14px;padding:18px 16px;min-height:126px}
    .stApp [data-testid="stMetricLabel"] p {white-space:normal!important;overflow:visible!important}
    .stApp [data-testid="stMetricValue"] {color:#f0c875!important;font-size:clamp(1.4rem,2.4vw,2rem)!important}
    .stApp [data-testid="stMetricValue"] div {white-space:normal!important;overflow:visible!important;text-overflow:clip!important;overflow-wrap:anywhere}
    .stApp [data-testid="stSidebar"] {background:#0c1d2e;color:#edf3fa;border-right:1px solid #2a4058}
    .stApp button[data-baseweb="tab"] {color:#c6d7e8!important;padding:12px 5px}
    .stApp button[data-baseweb="tab"][aria-selected="true"] {color:#f0c875!important}
    .stApp [data-baseweb="tab-highlight"] {background:#f0c875!important}
    .stApp [data-baseweb="tab-list"] {gap:1.4rem;overflow-x:auto}
    .stApp input,.stApp textarea {color:#f0f5fc!important;background:#132b40!important}
    .stApp [data-baseweb="select"] > div {color:#f0f5fc!important;background:#132b40!important}
    .stApp [data-baseweb="select"] span {color:#f0f5fc!important}
    .stApp [data-testid="stExpander"] {background:#102134;border-color:#35506b;color:#edf3fa}
    .stApp [data-testid="stDownloadButton"] button,.stApp [data-testid="stLinkButton"] a {background:#17334b;color:#f4e1ba!important;border:1px solid #58718a;border-radius:9px;min-height:42px}
    .stApp [data-testid="stAlert"],.stApp [data-testid="stAlert"] > div {background:#e9f2fc!important;border-radius:10px}
    .stApp [data-testid="stAlert"] [data-testid="stMarkdownContainer"] {color:#152c44!important}
    .masthead {color:#e8bf70;letter-spacing:3px;font-size:0.76rem;margin:0 0 0.7rem}
    .edition {color:#b8cce0;font-size:0.95rem;margin-bottom:0.7rem}
    .status-strip {color:#d7e5f3;background:#10263a;border-left:3px solid #e8bf70;border-radius:7px;padding:11px 15px;margin:8px 0 18px;font-size:0.88rem}
    @media(max-width:700px){.stApp [data-testid="stMainBlockContainer"]{padding-top:4.5rem!important;padding-left:1rem;padding-right:1rem}.stApp [data-testid="stMetricValue"]{font-size:1.6rem!important}.stApp [data-baseweb="tab-list"]{gap:1rem}}
    </style>""",unsafe_allow_html=True)
    st.markdown('<div class="masthead">ZABATISSU / ENGINEERING INTELLIGENCE</div>',unsafe_allow_html=True)
    st.title('Energy Performance Intelligence')
    st.markdown('<div class="edition">Data Center Edition · v2.2 · Energy, infrastructure and cost — in one clear view.</div>',unsafe_allow_html=True)
    if demo:
        st.info('PUBLIC DEMO · Synthetic data only. CSV upload is available in the downloadable customer edition.')
    else:
        st.info('CUSTOMER EDITION · Run locally for your own CSV analysis. Demo data remains synthetic.')
    with st.sidebar:
        st.header('Analysis controls')
        st.caption('Demo build: 2.2 · Display refresh')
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
    status = 'SYNTHETIC DEMO' if mode.startswith('SYNTHETIC') else 'IMPORTED DATA · UNVERIFIED'
    st.markdown(f'<div class="status-strip">{status} · {len(data):,} intervals · {m["hours"]:,.0f} observed hours · {m["coverage"]:.1f}% coverage</div>',unsafe_allow_html=True)
    cols=st.columns(4)
    cols[0].metric('Observed-period PUE',f'{m["pue"]:.3f}',help='Total facility energy divided by total IT energy for this period.')
    cols[1].metric('Facility energy · MWh',f'{m["facility_kwh"]/1000:,.2f}',help=f'{m["facility_kwh"]:,.2f} kWh. 1 MWh = 1,000 kWh.')
    cols[2].metric('Infrastructure · MWh',f'{m["infrastructure_kwh"]/1000:,.2f}',help=f'{m["infrastructure_kwh"]:,.2f} kWh. Includes cooling and other supporting systems.')
    cols[3].metric('Energy charge · USD',f'${m["energy_charge"]:,.0f}',help=f'Unrounded estimate: ${m["energy_charge"]:,.2f}. Flat-rate energy charges only.')
    overview,quality,scenarios,evidence,export=st.tabs(['Overview','Data quality','Scenarios','Investigations','Reports'])
    def figure(title,ylabel):
        f=go.Figure()
        f.update_layout(title=dict(text=title,font=dict(color='#f4e2bb',size=19)),template='plotly_dark',paper_bgcolor='#081421',plot_bgcolor='#10263a',font=dict(color='#dce7f4',size=13),height=340,margin=dict(l=65,r=25,t=60,b=65),legend=dict(orientation='h',y=-0.22,font=dict(color='#dce7f4')),hoverlabel=dict(bgcolor='#17334b',font_color='#ffffff'),yaxis_title=ylabel,xaxis_title='UTC date')
        f.update_xaxes(color='#c4d5e6',gridcolor='#294158',zerolinecolor='#486077',automargin=True)
        f.update_yaxes(color='#c4d5e6',gridcolor='#294158',zerolinecolor='#486077',automargin=True)
        return f
    with overview:
        f=figure('Daily energy profile','Energy · MWh')
        for field,name,color in [('facility_kwh','Facility',GOLD),('it_kwh','IT',BLUE)]:f.add_trace(go.Scatter(x=daily.index,y=daily[field]/1000,name=name,line=dict(color=color,width=3)))
        st.plotly_chart(f,width='stretch',theme=None,config={'displayModeBar':False})
        p=figure('Daily PUE','Energy ratio');p.add_trace(go.Scatter(x=daily.index,y=daily.pue,name='PUE',line=dict(color=GOLD,width=3)));st.plotly_chart(p,width='stretch',theme=None,config={'displayModeBar':False})
        a,b,c=st.columns(3);a.metric('IT energy · MWh',f'{m["it_kwh"]/1000:,.2f}',help=f'{m["it_kwh"]:,.2f} kWh');b.metric('Infrastructure share',f'{m["infrastructure_share"]:.1f}%');c.metric('Flagged intervals',m['flagged'])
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
        st.subheader('Model an infrastructure improvement')
        st.caption('Adjust sidebar assumptions. These are hypothetical scenarios, not achieved savings.')
        a,b,c=st.columns(3);a.metric('Energy reduction · MWh',f'{m["saved_kwh"]/1000:,.2f}',help=f'{m["saved_kwh"]:,.2f} kWh');b.metric('Period reduction · USD',f'${m["period_savings"]:,.2f}');c.metric('Scenario PUE',f'{m["scenario_pue"]:.3f}')
        st.metric('Annualized scenario cost reduction',f'${m["annualized_savings"]:,.2f}')
        if m['simple_payback_years'] is not None:st.metric('Illustrative simple payback',f'{m["simple_payback_years"]:.2f} years')
        else:st.caption('Enter a positive implementation cost and use a positive savings scenario to show simple payback.')
        st.warning('Scenario only: fixed IT energy; annual projection uses 8,760 hours. It is not a normalized forecast or verified saving. It excludes demand charges, taxes, incremental operating costs, financing and discounted cash flow.')
    with evidence:
        st.subheader('Investigate unusual operating periods')
        st.caption('A threshold flag starts an investigation; it does not diagnose a fault.')
        flags=data[data.pue>threshold].copy()
        st.write(f'{len(flags):,} intervals exceed PUE {threshold:.2f}. Showing up to 200.')
        st.dataframe(flags.head(200),hide_index=True,width='stretch',column_config={'timestamp':st.column_config.DatetimeColumn('Start · UTC',format='YYYY-MM-DD HH:mm'),'interval_hours':st.column_config.NumberColumn('Hours',format='%.2f'),'facility_kwh':st.column_config.NumberColumn('Facility · kWh',format='%.2f'),'it_kwh':st.column_config.NumberColumn('IT · kWh',format='%.2f'),'infrastructure_kwh':st.column_config.NumberColumn('Infrastructure · kWh',format='%.2f'),'pue':st.column_config.NumberColumn('PUE',format='%.3f')})
        st.markdown('1. Verify meter values and IT load.\n2. Compare weather, cooling mode and maintenance history.\n3. Assign an owner and collect evidence.\n4. Review findings with the facility team before action.\n5. Verify effectiveness after an approved intervention.')
        st.download_button('Download investigation register', flags.assign(owner='',hypothesis='',evidence_reference='',status='To investigate',effectiveness_check='').to_csv(index=False).encode(),file_name='ZABATISSU_Investigation_Register.csv',mime='text/csv')
    with export:
        st.subheader('Your report and data exports')
        boundary=st.text_input('Meter boundary / facility alias',value='Illustrative data center' if demo else '',max_chars=300)
        notes=st.text_area('Observations and limitations',value='Synthetic data illustrates one 24-hour increase in supporting infrastructure consumption. No measured customer savings are claimed.' if mode.startswith('SYNTHETIC') else '',max_chars=5000)
        report=report_html(m,source,boundary,mode,notes)
        report_col,metrics_col=st.columns(2)
        results_col,template_col=st.columns(2)
        report_col.download_button('Download HTML report',report.encode(),file_name='ZABATISSU_Energy_Report.html',mime='text/html')
        metrics=pd.DataFrame([{'metric':'data_mode','value':mode}]+[{'metric':k,'value':v} for k,v in m.items()])
        metrics_col.download_button('Download metrics CSV',metrics.to_csv(index=False).encode(),file_name='ZABATISSU_Metrics.csv',mime='text/csv')
        results_col.download_button('Download interval results',data.to_csv(index=False).encode(),file_name='ZABATISSU_Interval_Results.csv',mime='text/csv')
        template_col.download_button('Download input template',(ROOT/'data/Input_Template.csv').read_bytes(),file_name='Input_Template.csv',mime='text/csv')
        with st.expander('CSV specification and privacy',expanded=False):
            st.code('timestamp,interval_hours,facility_kwh,it_kwh\n2026-01-01T00:00:00Z,1,1200,1000',language='text')
            st.write('Use interval START timestamps with UTC offsets; interval hours >0 and ≤24; IT >0; facility ≥ IT. One facility. Upload interval kWh, not cumulative counters or instantaneous kW. Rejects invalid rows, duplicates and overlaps. Maximum 20 MB / 100,000 rows.')
            st.write('Hosted Streamlit processes data on its server. This application does not intentionally write uploaded records to disk or cache. It is not a security or deletion guarantee. The downloadable local edition runs on your computer. The included standalone offline HTML alternative processes files in your browser.')
        with st.expander('Scope and methods'):
            st.write('Analytical decision support only. No live equipment controls, predictive AI, automated corrective-action closure, certified audit or regulatory compliance determination.')
            st.markdown('[DOE data center efficiency guide](https://www.energy.gov/sites/default/files/2024-07/best-practice-guide-data-center-design.pdf)')
        st.caption('The optional Initial Energy Data Review is a separate service, covering one facility and up to 30 days /10,000 rows, with a report and 30-minute discussion. Request a quote before sending operational records.')


if __name__ == "__main__":
    run(demo=True)
