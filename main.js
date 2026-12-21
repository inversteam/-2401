const form = document.querySelector('#filters');
const sortBy = document.querySelector('#sort');
const output = document.querySelector('#results');
const heading = document.querySelector('#count');
const rub = n => Number(n).toLocaleString('ru-RU',{style:'currency',currency:'RUB'});
const dateRu = d => d.split('-').reverse().join('.');
let sequence = 0;
function card(x, best) {
  const box = document.createElement('article');
  if (Number(x.income) === best) box.className='best';
  const terms = [x.cap?'Капитализация ежемесячно':'Выплата в конце',x.add?'Пополнение':'',x.take?'Снятие':''].filter(Boolean);
  box.innerHTML = `<div class="line"><div><b></b><small>от ${x.min.toLocaleString('ru-RU')} ₽</small></div>
  <div><small>Годовая ставка</small><strong>${x.rate.toLocaleString('ru-RU')} %</strong></div>
  <div class="gain"><small>${Number(x.income)===best?'Макс. доход':'Доход'}</small><strong>+${rub(x.income)}</strong></div>
  <div><small>К возврату</small><strong>${rub(x.total)}</strong></div></div>
  <details><summary>${terms.join(' · ')} — расчёт</summary>
  <p>Пополнение — ${x.add?'да':'нет'}. Частичное снятие — ${x.take?'да':'нет'}.</p>
  <div class="scroll"><table><thead><tr><th>Дата</th><th>Дней</th><th>Проценты</th><th>Итого</th></tr></thead><tbody>
  ${x.rows.map(([d,n,i,s])=>`<tr><td>${dateRu(d)}</td><td>${n}</td><td>${rub(i)}</td><td>${rub(s)}</td></tr>`).join('')}
  </tbody></table></div></details>`;
  box.querySelector('b').textContent=x.name;
  return box;
}
async function refresh(){
  const id=++sequence;
  output.replaceChildren();
  if (!form.checkValidity()){ heading.textContent='Проверьте поля формы'; return; }
  heading.textContent='Расчёт…';
  const query=new URLSearchParams(new FormData(form));
  query.set('sort',sortBy.value);
  try{
    const response=await fetch('/api/compare?'+query);
    const data=await response.json();
    if(id!==sequence) return;
    if(!response.ok){heading.textContent=data.error;return;}
    heading.textContent=data.length?'Подходящие вклады · '+data.length:'Совпадений нет. Измените сумму или фильтры.';
    const best=Math.max(...data.map(x=>Number(x.income)));
    output.replaceChildren(...data.map(x=>card(x,best)));
  }catch{
    if(id===sequence) heading.textContent='Сервер недоступен. Запустите app.py и повторите расчёт.';
  }
}
form.onsubmit=e=>{e.preventDefault();refresh();};
form.oninput=sortBy.onchange=refresh;
refresh();
