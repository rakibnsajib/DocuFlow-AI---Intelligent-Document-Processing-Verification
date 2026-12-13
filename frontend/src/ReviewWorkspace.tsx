// @ts-nocheck — adapted from the supplied JSX review prototype.
import React, {useState,useEffect,useRef,useMemo} from 'react';
import {ArrowLeft,ChevronLeft,ChevronRight,ChevronDown,CheckCircle2,AlertTriangle,Clock,FileText,FileSpreadsheet,Image as ImageIcon,FileUp,ZoomIn,ZoomOut,RotateCcw,RotateCw,Maximize2,Download,Plus,X,Check,ShieldCheck,Info,PanelLeft,ScanLine,LoaderCircle} from 'lucide-react';
import workerUrl from 'pdfjs-dist/build/pdf.worker.min.mjs?url';
import './ReviewWorkspace.css';

const pdfCache=new WeakMap();
const isPdf=f=>!!f&&(/\.pdf$/i.test(f.name)||f.type==='application/pdf');
const isImage=f=>!!f&&(/\.(png|jpe?g|webp|gif|bmp)$/i.test(f.name)||/^image\/(png|jpeg|webp|gif|bmp)/.test(f.type));
const isCsv=f=>!!f&&/\.csv$/i.test(f.name);
const isSheet=f=>!!f&&/\.(xlsx?|csv)$/i.test(f.name);
const fmtBytes=n=>n<1024?n+' B':n<1024*1024?(n/1024).toFixed(1)+' KB':(n/1024/1024).toFixed(1)+' MB';
const toMoney=v=>v===null||v===undefined||v===''?'—':Number(v).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
const hasValue=v=>v!==undefined&&v!==null&&String(v).trim()!==''&&String(v)!=='—';
function pdfFor(file){
 if(!pdfCache.has(file))pdfCache.set(file,(async()=>{
   const pdfjs=await import('pdfjs-dist/build/pdf.mjs');
   pdfjs.GlobalWorkerOptions.workerSrc=workerUrl;
   const bytes=new Uint8Array(await file.arrayBuffer());
   return await pdfjs.getDocument({data:bytes,isEvalSupported:false,disableFontFace:false,useSystemFonts:true,enableXfa:false}).promise;
 })());
 return pdfCache.get(file);
}
function usePdf(file){
 const [state,setState]=useState({file:null,pdf:null,error:null});
 useEffect(()=>{let stop=false;if(!isPdf(file)){setState({file,pdf:null,error:null});return}setState({file,pdf:null,error:null});pdfFor(file).then(pdf=>{if(!stop)setState({file,pdf,error:null})}).catch(e=>{if(!stop)setState({file,pdf:null,error:e?.message||'Unable to preview PDF'})});return()=>{stop=true}},[file]);
 return state.file===file?state:{pdf:null,error:null};
}
function useObjectUrl(file){const [url,setUrl]=useState('');useEffect(()=>{if(!file){setUrl('');return}const next=URL.createObjectURL(file);setUrl(next);return()=>URL.revokeObjectURL(next)},[file]);return url}
function PdfCanvas({pdf,pageNumber=1,width=540,rotation=0,small=false}){
 const ref=useRef(null),[loading,setLoading]=useState(true),[error,setError]=useState('');
 useEffect(()=>{let stop=false,task;setLoading(true);setError('');(async()=>{
   try{const page=await pdf.getPage(pageNumber);if(stop)return;
     const natural=page.getViewport({scale:1,rotation:(page.rotate+rotation+360)%360});
     const scale=Math.max(.05,width/natural.width);const viewport=page.getViewport({scale,rotation:(page.rotate+rotation+360)%360});const dpi=Math.min(window.devicePixelRatio||1,small?1:2);
     const canvas=ref.current;if(!canvas||stop)return;
     canvas.width=Math.floor(viewport.width*dpi);canvas.height=Math.floor(viewport.height*dpi);canvas.style.width=Math.round(viewport.width)+'px';canvas.style.height=Math.round(viewport.height)+'px';
     task=page.render({canvas,canvasContext:canvas.getContext('2d'),viewport,transform:dpi===1?null:[dpi,0,0,dpi,0,0],background:'#ffffff'});
     await task.promise;if(!stop)setLoading(false);
   }catch(e){if(!stop&&e?.name!=='RenderingCancelledException'){setError('Could not render this page.');setLoading(false)}}
 })();return()=>{stop=true;task?.cancel?.()}},[pdf,pageNumber,width,rotation,small]);
 return <div className={'pdf-canvas-wrap '+(small?'small':'')} style={{minWidth:width}}><canvas ref={ref} className="pdf-page" aria-label={small?'First-page thumbnail':'PDF page '+pageNumber}/>{loading&&<div className="pdf-loading"><LoaderCircle size={small?15:24} className="review-spinner"/></div>}{error&&<div className="pdf-error">{error}</div>}</div>
}
function Thumbnail({file,type}){
 const {pdf}=usePdf(file);const url=useObjectUrl(isImage(file)?file:null);
 if(pdf)return <div className="review-thumbnail-pdf"><PdfCanvas pdf={pdf} width={100} small/></div>;
 if(url)return <img className="review-thumbnail-img" src={url} alt="Uploaded document thumbnail"/>;
 const I=isSheet(file)||['XLS','XLSX','CSV'].includes(type)?FileSpreadsheet:/^(JPG|JPEG|PNG|TIFF|TIF)$/.test(type)?ImageIcon:FileText;
 return <div className="review-thumb-placeholder"><I size={26}/><div className="thumb-lines"><i/><i/><i/><i/></div><span>{type||'FILE'}</span></div>
}
function MiniStatus({doc}){const done=doc.status==='Processed';return <span className={'review-mini-status '+(done?'done':doc.status==='Needs review'?'attention':'waiting')}>{done?<CheckCircle2 size={13}/>:doc.status==='Needs review'?<AlertTriangle size={13}/>:<Clock size={13}/>} {done?'Processed':doc.status==='Needs review'?'Needs review':doc.status}</span>}
function IconControl({icon:I,label,onClick,disabled=false}){return <button className="review-icon-control" aria-label={label} title={label} onClick={onClick} disabled={disabled}><I size={18}/></button>}
function CsvPreview({file}){const [rows,setRows]=useState([]),[error,setError]=useState('');useEffect(()=>{let live=true;file.slice(0,128*1024).text().then(s=>{if(!live)return;let rows=[],row=[],field='',inQuote=false;let ended=false;for(let i=0;i<s.length;i++){const c=s[i];if(c==='"'){if(inQuote&&s[i+1]==='"'){field+='"';i++}else inQuote=!inQuote}else if(c===','&&!inQuote){row.push(field);field=''}else if((c==='\n'||c==='\r')&&!inQuote){if(c==='\r'&&s[i+1]==='\n')i++;row.push(field);rows.push(row);row=[];field='';if(rows.length>=26){ended=true;break}}else field+=c}if(!ended&&(field||row.length)){row.push(field);rows.push(row)}setRows(rows)}).catch(()=>live&&setError('Unable to read this CSV.'));return()=>{live=false}},[file]);
 return <div className="review-sheet"><div className="review-sheet-head"><FileSpreadsheet size={19}/><div><b>{file.name}</b><span>CSV preview · first 25 data rows</span></div></div>{error?<p>{error}</p>:rows.length?<div className="review-sheet-table"><table><thead><tr>{rows[0].slice(0,15).map((v,i)=><th key={i}>{v||'Column '+(i+1)}</th>)}</tr></thead><tbody>{rows.slice(1).map((r,i)=><tr key={i}>{rows[0].slice(0,15).map((_,j)=><td key={j}>{r[j]??''}</td>)}</tr>)}</tbody></table></div>:<p>No CSV rows to preview.</p>}</div>
}
function SourceViewer({file,doc}){
 const {pdf,error}=usePdf(file);
 const fileUrl=useObjectUrl(file);
 const [page,setPage]=useState(1),[zoom,setZoom]=useState(100),[rotation,setRotation]=useState(0),[fitWidth,setFitWidth]=useState(540);
 const box=useRef(null);
 useEffect(()=>{setPage(1);setZoom(100);setRotation(0)},[file]);
 useEffect(()=>{if(!box.current)return;const observe=new ResizeObserver(entries=>{setFitWidth(Math.max(220,Math.min(590,entries[0].contentRect.width-52)))});observe.observe(box.current);return()=>observe.disconnect()},[]);
 const pages=pdf?.numPages||1,width=Math.round(fitWidth*zoom/100),viewable=!!pdf||isImage(file);
 return <div className="review-viewer">
   <div className="review-viewer-heading"><div><div className="review-viewer-title"><FileText size={18}/><span>{doc.name}</span></div><small>{file?fmtBytes(file.size)+' · Local preview':doc.type+' · Original unavailable in this session'}</small></div>{fileUrl&&<a className="review-original-link" href={fileUrl} download={file.name} title="Download original local file"><Download size={16}/> Original</a>}</div>
   <div className="review-preview-stage" ref={box}>
    {isPdf(file)&&!pdf&&!error&&<div className="review-media-empty"><LoaderCircle size={32} className="review-spinner"/><b>Opening document…</b><p>Rendering the PDF in your browser.</p></div>}
    {pdf&&<div className="review-page-area"><PdfCanvas key={doc.id} pdf={pdf} pageNumber={page} width={width} rotation={rotation}/></div>}
    {isImage(file)&&fileUrl&&<div className="review-page-area"><div className="review-image-frame" style={{width,transform:'rotate('+rotation+'deg)'}}><img src={fileUrl} alt={doc.name}/></div></div>}
    {isCsv(file)&&<CsvPreview file={file}/>}
    {(!file||error||(file&&!isPdf(file)&&!isImage(file)&&!isCsv(file)))&&<div className={'review-media-empty '+(!file&&doc.extracted_text?'has-extracted-text':'')}><span className="review-file-large">{isSheet(file)?<FileSpreadsheet size={33}/>:<FileText size={33}/>}</span><b>{error?'PDF preview unavailable':!file?'Original document is unavailable':'Preview not available for this format'}</b><p>{error?'The file may be damaged, password-protected or unsupported.':!file?'The API does not serve original files. Extracted text is shown below when available.':'Download the original to inspect it in its native application.'}</p>{!file&&doc.extracted_text&&<pre className='review-extracted-text'>{doc.extracted_text}</pre>}{fileUrl&&<a className="btn secondary" href={fileUrl} download={file.name}><Download size={16}/> Download original</a>}</div>}
   </div>
   <div className="review-viewer-toolbar"><div className="review-pages"><IconControl icon={ChevronLeft} label="Previous page" disabled={page<=1} onClick={()=>setPage(p=>Math.max(1,p-1))}/><span><b>{page}</b> / {pages}</span><IconControl icon={ChevronRight} label="Next page" disabled={page>=pages} onClick={()=>setPage(p=>Math.min(pages,p+1))}/></div><div className="review-viewer-tools"><IconControl icon={RotateCcw} label="Rotate left" disabled={!viewable} onClick={()=>setRotation(v=>(v-90+360)%360)}/><IconControl icon={RotateCw} label="Rotate right" disabled={!viewable} onClick={()=>setRotation(v=>(v+90)%360)}/><span className="review-tool-divider"/><IconControl icon={ZoomOut} label="Zoom out" disabled={!viewable||zoom<=50} onClick={()=>setZoom(v=>Math.max(50,v-10))}/><span className="review-zoom">{zoom}%</span><IconControl icon={ZoomIn} label="Zoom in" disabled={!viewable||zoom>=200} onClick={()=>setZoom(v=>Math.min(200,v+10))}/><IconControl icon={Maximize2} label="Fit to view" disabled={!viewable} onClick={()=>{setZoom(100);setRotation(0)}}/></div><span className="review-local-label"><ShieldCheck size={14}/> {file?'Local preview':'Extracted text'}</span></div>
 </div>
}
const REQUIRED=[['Invoice number','invoice','text'],['Invoice date','invoiceDate','date'],['Supplier name','supplier','text'],['Customer name','customer','text'],['Currency','currency','text'],['Subtotal','subtotal','number'],['Invoice total','total','number']];
const FINANCIAL=[['Subtotal','subtotal','number'],['Discount','discount','number'],['Shipping','shipping','number'],['Tax','tax','number'],['Invoice total','total','number']];
function toDraft(doc){return {...doc,invoice:doc.invoice==='—'?'':doc.invoice||'',invoiceDate:doc.invoiceDate||'',currency:doc.currency||'',lineItems:(doc.lineItems||[]).map(x=>({...x}))}}
function validate(draft){const missing=REQUIRED.filter(([,k,type])=>!hasValue(draft[k])||(type==='number'&&!Number.isFinite(Number(draft[k]))));const moneyKeys=['subtotal','total'];const adjustmentsValid=['discount','shipping','tax'].every(k=>!hasValue(draft[k])||Number.isFinite(Number(draft[k])));const totalsReady=adjustmentsValid&&moneyKeys.every(k=>hasValue(draft[k])&&Number.isFinite(Number(draft[k])));const difference=totalsReady?Math.round((Number(draft.total)-Number(draft.subtotal)+Number(draft.discount||0)-Number(draft.shipping||0)-Number(draft.tax||0))*100)/100:null;const items=draft.lineItems||[];const badItems=items.some(i=>!hasValue(i.description)||['quantity','unitPrice','amount'].some(k=>!hasValue(i[k])||!Number.isFinite(Number(i[k]))));const itemDifference=items.length&&!badItems&&totalsReady?Math.round((items.reduce((s,i)=>s+Number(i.amount),0)-Number(draft.subtotal))*100)/100:null;return {missing,difference,items,badItems,itemDifference,ok:missing.length===0&&difference===0&&(!items.length||(!badItems&&itemDifference===0))}}
function ReviewField({label,k,type,value,onChange,optional=false}){return <label className={'review-field '+(!optional&&!hasValue(value)?'unfilled':'')}><span>{label}{!optional&&!hasValue(value)&&<i title="Missing field"/>}</span><input aria-label={label} type={type} step={type==='number'?'0.01':undefined} value={value??''} placeholder={type==='date'?undefined:type==='number'?'0.00':'Not extracted'} onChange={e=>onChange(k,e.target.value)}/></label>}
function Section({title,children,extra}){const [expanded,setExpanded]=useState(true);return <section className="review-field-section"><button className="review-section-heading" onClick={()=>setExpanded(v=>!v)} aria-expanded={expanded}><span>{title}</span>{extra&&<small>{extra}</small>}<ChevronDown size={15} className={expanded?'':'closed'}/></button>{expanded&&<div className="review-section-content">{children}</div>}</section>}
export default function ReviewWorkspace({docs,selectedId,files,onSelect,onExit,onConfirm,onLater,onAdd,onDetails,saving=false}){
 const current=docs.find(d=>d.id===selectedId)||docs[0];
 const [draft,setDraft]=useState(()=>toDraft(current||{}));
 const [filter,setFilter]=useState('All documents');
 const [mobileBatch,setMobileBatch]=useState(false);
 const [reason,setReason]=useState('');
 useEffect(()=>{if(current){setDraft(toDraft(current));setReason('')}},[current?.id,current?.invoice,current?.total,current?.status]);
 const check=useMemo(()=>validate(draft),[draft]);
 const update=(k,v)=>setDraft(d=>({...d,[k]:v}));
 const saved=(status)=>({...draft,subtotal:hasValue(draft.subtotal)?Number(draft.subtotal):null,discount:hasValue(draft.discount)?Number(draft.discount):null,shipping:hasValue(draft.shipping)?Number(draft.shipping):null,tax:hasValue(draft.tax)?Number(draft.tax):null,total:hasValue(draft.total)?Number(draft.total):null,...status});
 const select=id=>{if(current&&id!==current.id){onSelect(id);setMobileBatch(false)}};
 const items=draft.lineItems||[];
 const shown=docs.filter(d=>filter==='All documents'||(filter==='Processed'?d.status==='Processed':d.status!=='Processed'));
 const done=docs.filter(d=>d.status==='Processed').length;
 if(!current)return <div className="review-empty-batch"><FileUp size={34}/><h2>No documents in this batch</h2><button className="btn primary" onClick={onAdd}>Upload documents</button></div>;
 return <div className="review-workspace">
  <div className="review-page-header"><div className="review-page-heading"><button className="review-back" onClick={onExit}><ArrowLeft size={17}/> <span>Documents</span></button><div className="review-title-separator"/><div><div className="review-header-kicker">DOCUMENT REVIEW</div><h1>Review documents</h1></div></div><div className="review-head-actions"><span className="review-batch-progress"><span><span style={{width:docs.length?done/docs.length*100+'%':'0%'}}/></span><b>{done} of {docs.length}</b> processed</span><button className="btn secondary" onClick={onDetails}>History & all invoices</button><button className="btn secondary review-add" onClick={onAdd}><Plus size={16}/> Add documents</button></div></div>
  <div className="review-mobile-tabs"><button className="btn secondary" onClick={()=>setMobileBatch(v=>!v)}><PanelLeft size={16}/> Batch ({docs.length})</button><span>{current.name}</span></div>
  <div className="review-three-panel">
    <aside className={'review-batch '+(mobileBatch?'mobile-open':'')}><div className="review-batch-heading"><h2>Documents <span>{docs.length}</span></h2><p>Select a file to review</p><label className="review-batch-filter"><select aria-label="Filter batch" value={filter} onChange={e=>setFilter(e.target.value)}>{['All documents','Awaiting review','Processed'].map(v=><option key={v}>{v}</option>)}</select><ChevronDown size={14}/></label></div><div className="review-batch-list">{shown.map(d=><button className={'review-thumb-button '+(d.id===current.id?'active':'')} onClick={()=>select(d.id)} key={d.id} aria-pressed={d.id===current.id}><div className="review-thumb-media"><Thumbnail file={files[d.id]} type={d.type}/></div><div className="review-thumb-meta"><b title={d.name}>{d.name}</b><MiniStatus doc={d}/></div></button>)}{!shown.length&&<p className="review-batch-empty">No matching documents</p>}</div><div className="review-batch-footer"><ShieldCheck size={15}/> Original previews are kept in browser memory for this session.</div></aside>
    <SourceViewer key={current.id} file={files[current.id]} doc={current}/>
    <aside className="review-extracted"><div className="review-extracted-head"><div><h2>Extracted data</h2><p>Review and correct invoice fields</p></div><span className="review-scan-icon"><ScanLine size={19}/></span></div><div className="review-fields-scroll">
      <div className={'review-extraction-notice '+(current.status==='Processed'?'completed':'')}><span>{current.status==='Processed'?<CheckCircle2 size={19}/>:<Info size={19}/>}</span><div><b>{current.status==='Processed'?'Extraction complete':current.status==='Failed'?'Processing failed':current.status==='Needs review'?'Review required':'Processing in progress'}</b><p>{current.error||'Fields below come from the document API. Check them against the source before saving corrections.'}</p></div></div>
      <Section title="Invoice details" extra={check.missing.length?check.missing.length+' missing':'Complete'}>
        {REQUIRED.slice(0,5).map(([label,k,type])=><ReviewField key={k} label={label} k={k} type={type} value={draft[k]} onChange={update}/>)}
      </Section>
      <Section title="Financial information">
        {FINANCIAL.map(([label,k,type])=><ReviewField key={k} label={label} k={k} type={type} value={draft[k]} onChange={update} optional={k==='discount'||k==='shipping'||k==='tax'}/>)}
        <div className={'review-validation '+(check.difference===0?'pass':'warning')}>{check.difference===0?<CheckCircle2 size={16}/>:<AlertTriangle size={16}/>}<span>{check.difference===0?'Financial total matches':check.difference===null?'Enter valid amounts to check the total':'Total mismatch: '+toMoney(Math.abs(check.difference))}</span></div>
      </Section>
      <Section title="Line items" extra={items.length+' items'}>
        {items.map((item,i)=><div className="review-line-item" key={i}><div className="review-line-heading"><b>Item {i+1}</b><IconControl icon={X} label={'Remove item '+(i+1)} onClick={()=>update('lineItems',items.filter((_,j)=>j!==i))}/></div>{[['Description','description','text'],['Quantity','quantity','number'],['Unit price','unitPrice','number'],['Amount','amount','number']].map(([label,k,type])=><label className="review-mini-field" key={k}><span>{label}</span><input aria-label={'Item '+(i+1)+' '+label} type={type} step={type==='number'?'0.01':undefined} value={item[k]??''} onChange={e=>update('lineItems',items.map((it,j)=>j===i?{...it,[k]:e.target.value}:it))}/></label>)}</div>)}
        {!items.length&&<p className="review-line-empty">No line items available yet.</p>}
        <button className="review-add-item" onClick={()=>update('lineItems',[...items,{description:'',quantity:'',unitPrice:'',amount:''}])}><Plus size={16}/> Add line item</button>
      </Section>
      <Section title="Validation summary"><div className="review-summary-row"><span>Required fields</span><b className={check.missing.length?'attention':'ok'}>{check.missing.length?check.missing.length+' missing':'Complete'}</b></div><div className="review-summary-row"><span>Financial total</span><b className={check.difference===0?'ok':'attention'}>{check.difference===0?'Matched':'Review'}</b></div><div className="review-summary-row"><span>Line items</span><b className={!items.length||check.badItems||check.itemDifference!==0?'attention':'ok'}>{!items.length?'Not entered':check.badItems?'Incomplete':check.itemDifference===0?'Matched':'Mismatch'}</b></div></Section>
    </div><div className="review-form-footer"><div className="review-confirm-notice">{check.ok?<><CheckCircle2 size={15}/> Local checks pass; verify the source.</>:<><AlertTriangle size={15}/> Check missing fields and totals against the source.</>}</div><label className="review-reason"><span>Correction reason</span><input aria-label="Correction reason" value={reason} onChange={e=>setReason(e.target.value)} placeholder="Required to save changes" maxLength={500}/></label><div className="review-form-actions"><button className="btn secondary" onClick={()=>onLater(current.id)}>Review later</button><button className="btn primary" disabled={!reason.trim()||saving||!current.hasInvoice} onClick={()=>onConfirm(saved({}),reason)}><Check size={17}/> {saving?'Saving…':'Save correction'}</button></div></div></aside>
  </div>
 </div>
}

