import os,json
import streamlit as st
from multi_engine import CAT,ITEMS,KEYS,start,report
st.set_page_config(page_title='UC Outcome Builder',page_icon='🧾',layout='wide')
st.title('UC Outcome Builder')
st.caption('Independent PM research prototype • Bengaluru • Home, beauty & wellness services • Advisory only')
st.info('Describe the outcome you need, confirm your checklist, and review relevant listed services. For detailed bathroom package coverage, open the Bathroom package comparison page.')
st.warning('Public catalogue snapshot v0.2. Category listings are not guarantees of scope, price, availability or suitability. No bookings, messaging or account actions. Do not enter personal data or documents. Seek qualified help for hazards.')
with st.sidebar:
 mode=st.radio('Evaluation mode',['AI-assisted','Rules-only baseline'])
 try:key=st.secrets.get('GROQ_API_KEY','');model=st.secrets.get('GROQ_MODEL','openai/gpt-oss-20b')
 except Exception:key='';model='openai/gpt-oss-20b'
 key=key or os.getenv('GROQ_API_KEY','');model=os.getenv('GROQ_MODEL',model)
 st.caption('AI configured' if key else 'No API key configured; AI requests use labelled fallback.')
 if st.button('Reset task'):st.session_state.clear();st.rerun()
 st.markdown('**Supported service families**')
 for f in sorted({r['family'] for r in ITEMS.values()}):st.caption(f)
with st.form('need_input'):
 city=st.selectbox('Service city',['Bengaluru','Other city / unsure'])
 need=st.radio('Do you have a genuine current service need?',['Unsure','Yes','No'],horizontal=True)
 desc=st.text_area('What would you like to get done?',max_chars=1500,placeholder='Example: Clean my kitchen and check why my AC is not cooling.')
 consent=st.checkbox('For AI mode, I agree to send this non-personal description to the Groq API.')
 run=st.form_submit_button('Understand my requirements',type='primary')
if run:
 st.session_state.pop('multi_result',None);st.session_state['multi_rev']=st.session_state.get('multi_rev',0)+1
 if mode=='AI-assisted' and not consent:st.session_state['multi_extract']=None;st.error('Consent required for AI mode, or choose Rules-only.')
 else:st.session_state['multi_extract']=start(desc,city,need,'ai' if mode=='AI-assisted' else 'rules',key,model)
ex=st.session_state.get('multi_extract')
if ex:
 if ex['route']!='confirm':
  st.info({'no_need':'No current need. No booking recommended.','safety_escalation':'Potential hazard or medical issue. Do not proceed with a service recommendation; seek appropriate qualified or emergency help.','privacy_block':'Remove personal data or credentials before submitting.','location_unverified':'Only Bengaluru listings are grounded in this snapshot. Verify your city independently.','advisory_only':'This prototype cannot execute bookings, contact providers or offer discounts or memberships. Describe the underlying service need instead.','clarify':'Confirm a genuine need and describe it.'}.get(ex['route'],'No recommendation.'))
  st.json(ex['trace'])
 else:
  if any(t['tool']=='fallback' for t in ex['trace']):st.warning('AI failed or unavailable. Rules-only fallback, not a successful AI prediction.')
  st.subheader('2. Confirm your outcome checklist')
  st.caption('Add missing outcomes or remove unwanted ones. If a specific outcome is not listed, choose Unlisted or unclear requirement.')
  rev=st.session_state['multi_rev']
  with st.form(f'multi_confirm_{rev}'):
   chosen=st.multiselect('Only include what you genuinely need',list(KEYS),default=ex['keys'],format_func=lambda k:KEYS[k],key=f'multi_keys_{rev}')
   confirm=st.checkbox('I confirm these outcomes represent my actual needs.',key=f'multi_ok_{rev}')
   generate=st.form_submit_button('Generate Service Fit Report',type='primary')
  if generate:st.session_state['multi_result']=report(chosen,confirm,ex['trace'])
  res=st.session_state.get('multi_result')
  if res:
   st.subheader('3. Your Service Fit Report')
   st.info({'confirm':'Confirm your actual requirements first.','no_need':'No confirmed need. No booking recommended.','clarify':'Please correct the checklist.','clarify_or_review':'Review relevant listed options and scope questions; no package or booking is guaranteed.'}[res['decision']])
   if res['rows']:
    for r in res['rows']:
     with st.container(border=True):
      st.markdown('**'+r['requirement']+'**');st.caption(r['family']+' • '+r['fit']);st.write(r['candidate']);st.write('Clarify: '+r['question'])
      if r['source']:st.markdown(f"[Public catalogue · {r['record_id']}]({r['source']})")
    st.dataframe([{k:r[k] for k in ['requirement','candidate','fit']} for r in res['rows']],hide_index=True,use_container_width=True)
   st.caption('The report is advisory: no price, diagnosis, warranty, package inclusion, or availability is inferred. Verify official scope independently or defer.')
   with st.expander('Tool execution trace'):st.json(res['trace'])
   st.download_button('Download report JSON',json.dumps(res,indent=2,ensure_ascii=False),'service_fit_report.json','application/json')
   st.radio('Confidence in your next decision',['Not rated','1','2','3','4','5'],horizontal=True,key=f'multi_confidence_{rev}')
with st.expander('Knowledge base scope and provenance'):
 st.write(f"{len(ITEMS)} source-linked service and category entries • {CAT['status']} • Bengaluru.")
 st.write('Detailed bathroom package comparison remains available as a separate page. Other categories use listing-level evidence only. No current package-level coverage claim is made.')
