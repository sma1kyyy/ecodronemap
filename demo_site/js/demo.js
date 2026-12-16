export const demo = document.documentElement.dataset.station === 'demo';
const run = 'team_full_cage_2026';
const modes = document.querySelector('#stationModes');
modes.querySelector(demo ? '#demoMode' : '#localMode').setAttribute('aria-current','page');
modes.querySelector('#localMode').onclick = () => {
  if (demo) document.querySelector('#stationHelp').showModal();
  else openNode('power_link');
};
function openNode(id) {
  window.dispatchEvent(new CustomEvent('hud:open-node',{detail:{id}}));
}
const views = {
  dual:['Две камеры','11 секунд · Голубой — окружение, зелёный — мусор',['front','Вперёд · YOLO'],['lower','Вниз · YOLO']],
  flight:['Весь полёт','37 секунд · после взлёта подвес поворачивается вниз',['mainflight','Подвес · YOLO'],['optflight','Нижняя · YOLO']],
  survey:['Облёт','Вид вниз · Голубой — дроны и разметка, зелёный — мусор',['survey','Вниз']],
  photos:['Фото','Снимки из датасетов · YOLO и классификация предметов',['photos','Датасет']],
  archive:['Запись команды','1 мин 56 с · рамки команды и новый слой разметки и дронов',['archive','Вниз']],
  compare:['Два ракурса','4 секунды · архивный монтаж с исходными подписями',['compare','Запись с двух камер']],

};
function camera(initial) {
  let stop, observer;
  return {title:'Камеры',code:'Демо',width:920,height:620,
    html:'<div class="ed"><div class="ed-tabs"></div><div class="ed-note"></div><div class="ed-frames"></div></div>',
    onMount(root) {
      const tabs=root.querySelector('.ed-tabs'), frames=root.querySelector('.ed-frames');
      const win=root.closest('.hud-win');
      let active=initial, photoIndex=0;
      function display(key){
        stop?.();
        active=key;
        for(const btn of tabs.children) btn.setAttribute('aria-pressed',String(btn.dataset.key===key));
        const [,note,...sources]=views[key];
        root.querySelector('.ed-note').textContent=note;
        const clean=[];
        stop=()=>{clean.forEach(fn=>fn());frames.replaceChildren()};
        if(win?.classList.contains('is-minimized'))return;
        if(key==='photos'){
          const nav=root.querySelector('.ed-note');
          nav.innerHTML='<div class="ed-tabs"><button aria-label="Предыдущий снимок">←</button><span aria-live="polite">Загрузка…</span><button aria-label="Следующий снимок">→</button><button>Пауза</button></div>';
          const [prev,next,pause]=nav.querySelectorAll('button'), counter=nav.querySelector('span');
          const fig=document.createElement('figure'), img=new Image();
          fig.append(img);frames.append(fig);
          let total=0,auto=true,timer,closed=false;
          function play(on){
            clearTimeout(timer);auto=on;pause.textContent=on?'Пауза':'Слайд-шоу';
            if(on&&total)timer=setTimeout(()=>show(1),3300);
          }
          function show(delta){
            if(closed||!total)return;
            clearTimeout(timer);
            photoIndex=(total+photoIndex+delta)%total;
            counter.textContent=(photoIndex+1)+' / '+total;
            img.alt='Снимок '+(photoIndex+1);
            img.src='/assets/gallery/'+photoIndex+'.webp';
          }
          img.onload=()=>play(auto);
          img.onerror=()=>{counter.textContent='Ошибка загрузки';play(auto)};
          prev.onclick=()=>{play(false);show(-1)};
          next.onclick=()=>{play(false);show(1)};
          pause.onclick=()=>play(!auto);
          fetch('/api/demo/feed/count').then(r=>r.json()).then(data=>{
            total=data.photos;show(0);
          }).catch(()=>counter.textContent='Архив недоступен');
          clean.push(()=>{closed=true;clearTimeout(timer);img.onload=img.onerror=null;img.removeAttribute('src')});
          return;
        }
        for(const [src,label] of sources){
          const fig=document.createElement('figure'), v=document.createElement('video'), cap=document.createElement('figcaption');
          const file=({front:'mainflight',lower:'optflight'})[src]||src;
          v.muted=true;v.playsInline=true;v.controls=true;v.autoplay=true;v.loop=true;
          v.style.cssText='display:block;width:100%;height:100%;object-fit:contain;min-height:0';
          v.poster='/assets/clips/'+file+'.webp';v.src='/clips/'+file+'.mp4'+(key==='dual'?'#t=0,11':'');
          if(key==='dual')v.ontimeupdate=()=>{if(v.currentTime>=10.9){v.currentTime=0;v.play().catch(()=>{})}};
          fig.append(v,cap);frames.append(fig);cap.textContent=label;
          clean.push(()=>{v.ontimeupdate=null;v.pause();v.removeAttribute('src');v.load()});

        }
      }
      for(const [key,[name]] of Object.entries(views)){
        const b=document.createElement('button');b.textContent=name;b.dataset.key=key;
        b.onclick=()=>display(key);tabs.append(b);
      }
      display(active);
      if(win){
        let minimized=false;
        observer=new MutationObserver(()=>{
          const next=win.classList.contains('is-minimized');
          if(next!==minimized){minimized=next;display(active)}
        });
        observer.observe(win,{attributes:true,attributeFilter:['class']});
      }
    },
    onUnmount(){observer?.disconnect();stop?.()}
  };
}
export function demoSpec(id){
  if(id==='motors_front'||id==='motors_rear')return {title:'Автообход',width:720,height:640,html:'<iframe title="Автообход" style="border:0;width:100%;height:100%;min-height:340px" src="/assets/explore/index.html"></iframe>',onMount(){}};

  if(id==='cam_main'||id==='cam_opt')return camera(id==='cam_main'?'dual':'survey');
  if(id==='power_link')return {title:'Демо',width:460,height:300,
    html:'<div class="ed"><p>02 · Записи с двух камер и фотографии.<br>03 · Поиск мусора на записи облёта.<br>04 и 05 · Поиск и полёт в симуляторе.<br>06 · Готовая карта площадки.</p><div class="ed-tabs"><button>Камеры</button><button>Карта</button><button>Подключить дрон</button></div></div>',
    onMount(root){const [a,b,c]=root.querySelectorAll('.ed button');a.onclick=()=>openNode('cam_main');b.onclick=()=>openNode('rk3576_core');c.onclick=()=>modes.querySelector('#localMode').click()}};
  if(id==='rk3576_core')return {title:'Карта площадки',width:660,height:580,
    html:`<div class="ed"><div class="ed-tabs"><a href="/atlas">Atlas 4</a><a target="_blank" rel="noopener" href="/3d?run=${run}">3D-модель</a><a target="_blank" rel="noopener" href="/map?run=${run}">Мозаика</a><a download href="/api/archive.geojson?run=${run}">GeoJSON</a><a download href="/api/archive.csv?run=${run}">CSV</a><a download href="/files/${run}/cage_3d.obj">OBJ</a><button>Автообход</button></div><div class="ed-note">Архив облёта · координаты в метрах от начала локальной сетки</div><a target="_blank" rel="noopener" href="/3d?run=${run}"><img class="ed-map" alt="Мозаика площадки с находками" src="/files/${run}/annotated_map.jpg"></a><div class="ed-items"></div></div>`,
    async onMount(root){
      root.querySelector('.ed button').onclick=()=>location.assign('/assets/explore/index.html');
      const list=root.querySelector('.ed-items');
      try{
        const {items}=await (await fetch('/api/runs/'+run)).json();
        list.textContent='Отметок на карте · '+items.length;
        for(const item of items){
          const row=document.createElement('div');
          const name=({metal:'Металл',plastic:'Пластик',paper:'Бумага',other:'Другое'})[item.class]||item.class;
          row.textContent=name+' · '+Number(item.x_m).toFixed(2)+' / '+Number(item.y_m).toFixed(2)+' м';
          list.append(row);
        }
      }catch{list.textContent='Не удалось загрузить список находок'}
    }};
}
