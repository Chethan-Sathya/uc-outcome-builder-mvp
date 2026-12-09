import os, json
import streamlit as st
from engine import KB, REC, KEYS, COUNTED, start, report
st.set_page_config(page_title='UC Outcome Builder',page_icon='🧾',layout='wide')
st.title('UC Outcome Builder')
st.caption('Independent PM research prototype • Bengaluru bathroom cleaning • Advisory only')
st.warning('Draft public catalogue snapshot (KB v0.1). Package terms and availability are not live-verified. Do not enter names, phone numbers, addresses, booking IDs or private documents. No bookings or account actions are performed.')
with st.sidebar:
    st.header('Evaluation mode')
    mode=st.radio('Extraction approach',['AI-assisted','Rules-only baseline'])
    st.caption('The same confirmed-checklist coverage engine is used for both modes.')
    try: key=st.secrets.get('GROQ_API_KEY',''); model=st.secrets.get('GROQ_MODEL','openai/gpt-oss-20b')
    except Exception: key=''; model='openai/gpt-oss-20b'
    key=key or os.getenv('GROQ_API_KEY',''); model=os.getenv('GROQ_MODEL',model)
    st.caption('AI configured' if key else 'No API key configured; AI requests use labelled rules fallback.')
    if st.button('Reset task'): st.session_state.clear(); st.rerun()
with st.form('input'):
    market=st.selectbox('Service city',['Select','Bengaluru','Other city'])
    need=st.radio('Do you currently have a genuine cleaning need?',['Unsure','Yes','No'],horizontal=True)
    text=st.text_area('What would you like to get done?',max_chars=1500,placeholder='Example: Clean one bathroom, floor tiles and two mirrors.')
    consent=st.checkbox('If AI-assisted mode is selected, I agree to send this non-personal task description to the Groq API.')
    submit=st.form_submit_button('Understand my requirements',type='primary')
if submit:
    st.session_state.pop('result',None)
    st.session_state['revision']=st.session_state.get('revision',0)+1
    if mode=='AI-assisted' and not consent: st.session_state['extraction']=None; st.error('Consent is required for AI mode. Select rules-only if you prefer not to send text.')
    else: st.session_state['extraction']=start(text,market,need,'ai' if mode=='AI-assisted' else 'rules',key,model)
ex=st.session_state.get('extraction')
if ex:
    route=ex['route']; trace=ex['trace']
    if route!='confirm':
        st.info({'safety_escalation':'Potential safety concern. Do not proceed with a cleaning recommendation; seek appropriate qualified assistance.','privacy_block':'Please remove contact information and submit again.','out_of_scope':'Outside the Bengaluru bathroom-cleaning prototype. No recommendation.','no_need':'No genuine need: no booking recommended.','clarify':'Confirm Bengaluru, a genuine need and your description.'}.get(route,'No recommendation.'))
        st.json(trace)
    else:
        if any(t['tool']=='fallback' for t in trace): st.warning('AI unavailable or invalid response. Rules-only fallback used; this is not a successful live AI result.')
        st.subheader('2. Confirm your outcome checklist')
        st.caption('Correct omitted or misunderstood requirements. Quantity 0 means unknown; no quantity is assumed.')
        initial={r['key']:r['quantity'] for r in ex['rows']}; rev=st.session_state['revision']
        with st.form(f'confirm_{rev}'):
            chosen=st.multiselect('Select only the outcomes you genuinely need',list(KEYS),default=list(initial),format_func=lambda k:KEYS[k],key=f'needs_{rev}')
            # All counted fields displayed so newly selected items can be completed in the same form.
            cols=st.columns(3); quantities={}
            for i,k in enumerate(sorted(COUNTED)):
                with cols[i%3]: quantities[k]=st.number_input(KEYS[k]+' quantity (if selected)',min_value=0,max_value=20,value=initial.get(k) or 0,key=f'q_{rev}_{k}')
            confirmed=st.checkbox('I confirm that these are my actual requirements.',key=f'confirmed_{rev}')
            build=st.form_submit_button('Generate Service Fit Report',type='primary')
        if build:
            rows=[{'key':k,'quantity':(int(quantities[k]) or None) if k in COUNTED else None} for k in chosen]
            st.session_state['result']=report(rows,confirmed,trace)
        res=st.session_state.get('result')
        if res:
            st.subheader('3. Your Service Fit Report')
            st.info({'confirm':'Confirm your checklist first.','clarify':'Clarify missing quantities or invalid requirements before comparison.','no_need':'No confirmed need. No booking recommended.','review_supported_option':'At least one listed option matches the documented scope; independently confirm current terms before deciding.','clarify_or_defer':'Coverage is incomplete or uncertain. Verify current official terms or defer; no booking recommendation.'}[res['decision']])
            if res['rows']:
                headers=[REC[p]['name'] if p else 'No full package selected' for p in res['packages']]
                st.dataframe([{'Requirement':KEYS[r['key']]+(f" ({r['quantity']})" if r['quantity'] else ''),**{h:f"{c['state'].replace('_',' ').upper()} — {c['note']} [{', '.join(c['refs']) or 'policy'}]" for h,c in zip(headers,r['cells'])}} for r in res['rows']],hide_index=True,use_container_width=True)
                st.caption('Covered = documented snapshot scope, not a guarantee. Potential add-on = verify need and eligibility; never an instruction to purchase.')
                refs=sorted({x for r in res['rows'] for c in r['cells'] for x in c['refs']})
                with st.expander('Evidence and limitations',expanded=True):
                    for x in refs:
                        r=REC[x]; st.markdown(f"**{x} — {r['name']}**: {r['scope_paraphrase']}  \n*Limitation:* {r['limitations']}  \n[Public source]({r['source_urls'][0]})")
            st.subheader('4. Decide independently')
            st.write('Review the official catalogue yourself, clarify expectations or choose not to book. This prototype cannot perform any account action.')
            with st.expander('Tool execution trace'): st.json(res['trace'])
            st.caption('Optional evaluation export contains structured requirements, decisions and trace only; no raw task text or credentials.')
            st.download_button('Download report JSON',json.dumps(res,indent=2),'service_fit_report.json','application/json')
            st.radio('How confident are you in your next decision?',['Not rated','1','2','3','4','5'],horizontal=True,key=f'confidence_{rev}')
with st.expander('Knowledge base and scope'):
    st.write(KB['source_notes']); st.write('Knowledge version: '+KB['version']); st.write('Human source review pending.')
    for s in KB['sources']: st.markdown(f"[{s['source_id']}]({s['url']})")
