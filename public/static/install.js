if('serviceWorker' in navigator && window.isSecureContext && !navigator.userAgent.includes('ETaboAndroid/')){
  navigator.serviceWorker.register('/sw.js').catch(()=>{});
}
let installPrompt;
const trigger=document.querySelector('[data-install]');
if(trigger){
  trigger.hidden=window.matchMedia('(display-mode: standalone)').matches || !!navigator.standalone || navigator.userAgent.includes('ETaboAndroid/');
  addEventListener('beforeinstallprompt',e=>{e.preventDefault();installPrompt=e});
  addEventListener('appinstalled',()=>{trigger.hidden=true;});
  trigger.onclick=async()=>{
    if(installPrompt){const p=installPrompt;installPrompt=null;await p.prompt();return;}
    document.querySelector('#instructions').showModal();
  };
}
