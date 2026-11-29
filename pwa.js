'use strict';
(()=>{
  const installButton=document.querySelector('#installApp');
  const updateButton=document.querySelector('#updateApp');
  const helpButton=document.querySelector('#installHelpToggle');
  const helpPanel=document.querySelector('#installHelp');
  helpButton?.addEventListener('click',()=>{const open=helpPanel?.hidden; if(helpPanel)helpPanel.hidden=!open; helpButton.setAttribute('aria-expanded',String(!!open));});
  document.addEventListener('keydown',event=>{if(event.key==='Escape'&&helpPanel&&!helpPanel.hidden){helpPanel.hidden=true;helpButton?.setAttribute('aria-expanded','false')}});
  let installEvent=null;
  const ios=/iphone|ipad|ipod/i.test(navigator.userAgent)&&!('standalone' in navigator&&navigator.standalone);
  if(ios){document.documentElement.classList.add('ios-install-help')}
  window.addEventListener('beforeinstallprompt',event=>{
    event.preventDefault();installEvent=event;
    if(installButton)installButton.hidden=false;
  });
  window.addEventListener('appinstalled',()=>{
    installEvent=null;if(installButton)installButton.hidden=true;
  });
  installButton?.addEventListener('click',async()=>{
    if(!installEvent)return;
    installButton.disabled=true;
    try{await installEvent.prompt();await installEvent.userChoice;installEvent=null;installButton.hidden=true}
    finally{installButton.disabled=false}
  });
  if('serviceWorker' in navigator&&(location.protocol==='https:'||location.hostname==='localhost'||location.hostname==='127.0.0.1')){
    let hadController=!!navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener('controllerchange',()=>{
      if(hadController&&updateButton)updateButton.hidden=false;
      hadController=true;
    });
    updateButton?.addEventListener('click',()=>location.reload());
    navigator.serviceWorker.register('sw.js?v=106',{scope:'./'}).catch(()=>{});
  }
})();
