(() => {
  const data = window.TRAVEL_EXPERIENCES;
  const $ = id => document.getElementById(id);
  const form = $("budgetPlannerForm");
  const result = $("budgetPlannerResult");
  if (!data || !form || !result) return;

  const originCoords = {
    delhi:[28.6139,77.209], mumbai:[19.076,72.8777], indore:[22.7196,75.8577],
    bhopal:[23.2599,77.4126], jaipur:[26.9124,75.7873], goa:[15.2993,74.124],
    panaji:[15.4909,73.8278], kochi:[9.9312,76.2673], ernakulam:[9.9816,76.2999],
    munnar:[10.0889,77.0595], varanasi:[25.3176,82.9739], lucknow:[26.8467,80.9462],
    ahmedabad:[23.0225,72.5714], pune:[18.5204,73.8567], bengaluru:[12.9716,77.5946],
    bangalore:[12.9716,77.5946], chennai:[13.0827,80.2707], kolkata:[22.5726,88.3639],
    hyderabad:[17.385,78.4867], udaipur:[24.5854,73.7125],
    munnarhills:[10.0889,77.0595]
  };
  const styleWeights = {
    food:{stay:.32,food:.35,transport:.17,activities:.16},
    adventure:{stay:.28,food:.27,transport:.17,activities:.28},
    sightseeing:{stay:.31,food:.27,transport:.17,activities:.25},
    relaxed:{stay:.38,food:.28,transport:.17,activities:.17}
  };
  const labels = {stay:"Stay",food:"Food",transport:"Local & intercity transport",activities:"Activities & entry",buffer:"Emergency buffer"};
  const rupees = n => `₹${Math.round(n).toLocaleString("en-IN")}`;
  const escapeHtml = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));

  function key(value) { return String(value || "").trim().toLowerCase().replace(/[^a-z\s]/g, " ").replace(/\s+/g, " "); }
  function resolve(value) {
    const needle = key(value);
    return Object.values(data.destinations).find(profile => needle.includes(key(profile.city))) || data.fallback;
  }
  function haversineKm(a,b) {
    const rad = d => d * Math.PI / 180;
    const dLat=rad(b[0]-a[0]), dLon=rad(b[1]-a[1]);
    const h=Math.sin(dLat/2)**2+Math.cos(rad(a[0]))*Math.cos(rad(b[0]))*Math.sin(dLon/2)**2;
    return 6371*2*Math.atan2(Math.sqrt(h),Math.sqrt(1-h));
  }
  function transitEstimate(origin, profile, travelers) {
    const point = originCoords[key(origin)];
    if (!point || !profile.latitude || key(origin) === key(profile.city)) return {amount:0,known:false};
    const oneWay = haversineKm(point,[profile.latitude,profile.longitude]);
    return {amount:Math.round((450 + oneWay * 1.45) * travelers),known:true,km:Math.round(oneWay)};
  }
  function split(total, count, index) { return Math.floor(total*(index+1)/count)-Math.floor(total*index/count); }
  function distribute(total, weights) {
    const sum=weights.reduce((a,b)=>a+b,0)||1, result=[]; let used=0;
    weights.forEach((weight,index)=>{const amount=index===weights.length-1?total-used:Math.round(total*weight/sum);result.push(amount);used+=amount;});
    return result;
  }
  function specialty(profile, category, day) {
    const items=profile.specialties?.[category] || data.fallback.specialties[category];
    return items[(day-1)%items.length];
  }
  function routeClusters(profile,destination) {
    if(profile.routeClusters?.length)return profile.routeClusters;
    const catalogue=window.DISCOVERY_PLACES||[];
    const needle=key(destination);
    const matchedPlace=catalogue.find(p=>needle===key(p.name)||needle.includes(key(p.name)));
    const city=profile.city||matchedPlace?.city||destination.split(",")[0].trim();
    const matches=catalogue.filter(p=>p.kind==="tourist"&&key(p.city)===key(city)&&p.name&&p.lat!=null&&p.lng!=null);
    if(!matches.length)return [{area:`${city} city centre`,title:`${city} and nearby highlights`,stops:[{name:`Explore listed attractions in ${city}`,detail:"Search the discovery catalogue for current nearby listings and confirm opening details."}]}];
    const unassigned=[...matches], groups=[];
    while(unassigned.length&&groups.length<2){
      const group=[unassigned.shift()];
      while(unassigned.length&&group.length<4){
        const last=group[group.length-1];
        let bestIndex=0,bestDistance=Infinity;
        unassigned.forEach((place,index)=>{const d=haversineKm([last.lat,last.lng],[place.lat,place.lng]);if(d<bestDistance){bestDistance=d;bestIndex=index;}});
        group.push(unassigned.splice(bestIndex,1)[0]);
      }
      groups.push(group);
    }
    return groups.map((group,index)=>({
      area:index===0?`${city} central sights`:`${city} nearby highlights`,
      title:index===0?`${city} central landmarks`:`${city} second-area route`,
      stops:group.map(place=>({name:place.name,detail:`${place.category||"Tourist place"} · ${place.duration||"Check current visiting hours"}`,lat:place.lat,lng:place.lng}))
    }));
  }
  function mapRoute(cluster,city) {
    const stops=cluster.stops||[];
    if(!stops.length)return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(cluster.area+" "+city)}`;
    const point=stop=>`${stop.name}, ${city}`;
    const params=new URLSearchParams({api:"1",origin:point(stops[0]),destination:point(stops[stops.length-1]),travelmode:"driving"});
    if(stops.length>2)params.set("waypoints",stops.slice(1,-1).map(point).join("|"));
    return `https://www.google.com/maps/dir/?${params.toString()}`;
  }
  function createItinerary(profile, categories, days, dailyCap, style, intercity, destination, routes) {
    const styleCategory={food:"culture",adventure:"adventure",sightseeing:"culture",relaxed:"culture"}[style];
    const out=[];
    for(let i=0;i<days;i++){
      const dayStay=split(categories.stay,days,i), dayFood=split(categories.food,days,i);
      const dayTransport=split(categories.transport,days,i), dayActivities=split(categories.activities,days,i);
      const [breakfast,localMeal,dinner]=distribute(dayFood,[.24,.38,.38]);
      const [morningActivity,afternoonActivity]=distribute(dayActivities,[.42,.58]);
      const foodOne=specialty(profile,"food",i+1), foodTwo=specialty(profile,"food",i+2);
      const localSpecial=specialty(profile,styleCategory,i+1);
      const route=routes[i];
      const stops=route?.stops||[];
      const splitAt=Math.max(1,Math.ceil(stops.length/2));
      const morningStops=stops.slice(0,splitAt).map(stop=>stop.name).join(" + ");
      const afternoonStops=stops.slice(splitAt).map(stop=>stop.name).join(" + ");
      const transportLabel=intercity.known && dayTransport>0
        ? `Saver rail/bus + local rides · ${route?.area||profile.city||destination}`
        : "Local buses, shared rides and walking";
      const items=[
        {time:"Morning",title:"Budget guesthouse / hostel night",cost:dayStay,kind:"Stay"},
        {time:"Breakfast",title:`Local favourite: ${foodOne.title}`,cost:breakfast,kind:"Food"},
        {time:"Late morning",title:morningStops||localSpecial.title,cost:morningActivity,kind:"Experience",note:route?.title||localSpecial.description},
        {time:"Lunch",title:`Regional plate: ${foodTwo.title}`,cost:localMeal,kind:"Food"},
        {time:"Afternoon",title:transportLabel,cost:dayTransport,kind:"Transport"},
        {time:"Golden hour",title:afternoonStops||localSpecial.title,cost:afternoonActivity,kind:"Experience",note:afternoonStops?"Follow the suggested route; check access and closing times.":localSpecial.description},
        {time:"Dinner",title:"Neighbourhood thali or simple local meal",cost:dinner,kind:"Food"}
      ];
      let running=0;
      items.forEach(item=>{running+=item.cost;item.running=running;});
      out.push({number:i+1,items,total:running,cap:dailyCap,route});
    }
    return out;
  }
  function buildPlan() {
    const destination=$("plannerDestination").value.trim()||"India destination";
    const origin=$("plannerOrigin").value.trim();
    const budget=Math.max(500,Number($("plannerBudget").value)||5000);
    const days=Math.max(1,Math.min(10,Number($("plannerDays").value)||1));
    const travelers=Number($("plannerTravelers").value)||1;
    const style=$("plannerStyle").value;
    const cheapStay=$("plannerCheapStay").checked;
    const profile=resolve(destination), transit=transitEstimate(origin,profile,travelers);
    const weights={...(styleWeights[style]||styleWeights.sightseeing)};
    if(cheapStay){weights.stay-=.09;weights.activities+=.09;}
    const buffer=Math.round(budget*.10), pool=budget-buffer;
    const transport=Math.min(pool,Math.max(Math.round(pool*weights.transport),transit.amount));
    const remaining=pool-transport;
    const [stay,food,activities]=distribute(remaining,[weights.stay,weights.food,weights.activities]);
    const categories={stay,food,transport,activities,buffer};
    const floor=(profile.minimumDailyPerPerson+profile.minimumStayPerPerson)*travelers*days+transit.amount;
    const realistic=Math.ceil(floor*1.10);
    const dailyCap=Math.ceil(pool/days);
    const routes=routeClusters(profile,destination);
    const dayRoutes=Array.from({length:days},(_,index)=>index<routes.length?routes[index]:null);
    const plan=createItinerary(profile,categories,days,dailyCap,style,transit,destination,dayRoutes);
    const savings=Math.round(stay*.18);
    const shorter=Math.max(1,Math.min(days-1,Math.floor(Math.max(0,budget-transit.amount-buffer)/(Math.max(1,(profile.minimumDailyPerPerson+profile.minimumStayPerPerson)*travelers*1.1)))));
    const percentTotal=budget||1;

    const alert=budget<realistic
      ? `<div class="planner-alert is-tight"><b>This budget may be tight for ${days} ${days===1?"day":"days"}.</b><span>Our basic estimate is about ${rupees(realistic)} for ${travelers} ${travelers===1?"traveller":"travellers"}${transit.known?", including a rough saver-fare estimate":""}. Try hostels / homestays and overnight buses to free up about ${rupees(savings)}, or shorten the trip to ${shorter} ${shorter===1?"day":"days"}. Prices and transport fares vary; check before booking.</span></div>`
      : `<div class="planner-alert is-ready"><b>Your budget looks workable for this starter plan.</b><span>Keep the ${rupees(buffer)} emergency reserve untouched. This is a planning estimate; verify current fares, stay rates and entry fees.</span></div>`;
    const transitNote=transit.known
      ? `Rough round-trip saver travel estimate from ${escapeHtml(origin)}: ${rupees(transit.amount)} for ${travelers}. It is included in the transport allocation and prorated across the days.`
      : origin?`No route estimate for ${escapeHtml(origin)}. Check current rail/bus fares; the planner keeps that fare out of the allocation.`:"Add a supported origin city for an indicative saver rail/bus allowance.";
    const allocation=Object.entries(categories).map(([key,amount])=>{
      const pct=(amount/percentTotal*100).toFixed(1);
      return `<div class="budget-row"><div class="budget-row-head"><span>${labels[key]}</span><b>${rupees(amount)} <small>${pct}%</small></b></div><div class="budget-bar"><i style="width:${Math.min(100,Number(pct))}%;--bar:${key==="buffer"?"#d5a26b":key==="stay"?"#55765e":key==="food"?"#c87554":key==="transport"?"#6f93a1":"#8b8c63"}"></i></div></div>`;
    }).join("");
    const itinerary=plan.map(day=>{
      const route=day.route;
      const routeMarkup=route?`<section class="plan-day-route"><div><small>AREA ROUTE · DAY ${day.number}</small><b>${escapeHtml(route.area)}</b><span>${escapeHtml(route.title)}</span></div><ol>${route.stops.map(stop=>`<li><b>${escapeHtml(stop.name)}</b><small>${escapeHtml(stop.detail)}</small></li>`).join("")}</ol><a href="${escapeHtml(mapRoute(route,profile.city||destination))}" target="_blank" rel="noopener noreferrer">Open this route in Google Maps ↗</a></section>`:`<section class="plan-day-route plan-flex-day"><div><small>FLEX DAY · DAY ${day.number}</small><b>Choose a favourite area or take a slower day</b><span>Use the area guide below to add a stop that suits your pace.</span></div></section>`;
      return `<article class="plan-day"><header><div><span>DAY ${day.number}</span><h4>${escapeHtml(route?.area||profile.city||destination)}</h4></div><b>${rupees(day.total)} <small>/ ${rupees(day.cap)} daily cap</small></b></header>${routeMarkup}<ol>${day.items.map(item=>`<li><time>${item.time}</time><div><b>${escapeHtml(item.title)}</b>${item.note?`<small>${escapeHtml(item.note)}</small>`:""}</div><span>${rupees(item.cost)}</span></li>`).join("")}</ol><footer>Running day total <b>${rupees(day.total)}</b> · Remaining under cap <b>${rupees(Math.max(0,day.cap-day.total))}</b></footer></article>`;
    }).join("");
    const keyAreas=routes.map((route,index)=>`<article class="planner-area-card"><div><small>${index<days?`INCLUDED · DAY ${index+1}`:"ADD IF YOU HAVE TIME"}</small><h4>${escapeHtml(route.area)}</h4><p>${escapeHtml(route.title)}</p></div><ol>${route.stops.map(stop=>`<li><b>${escapeHtml(stop.name)}</b><span>${escapeHtml(stop.detail)}</span></li>`).join("")}</ol><a href="${escapeHtml(mapRoute(route,profile.city||destination))}" target="_blank" rel="noopener noreferrer">View route ↗</a></article>`).join("");
    const hacks=(profile.hacks||data.fallback.hacks).slice(0,5).map(t=>`<li>${escapeHtml(t)}</li>`).join("");
    const styleName=$("plannerStyle").selectedOptions[0].textContent;
    const copyText=[`${destination} · ${days}-day budget plan · ${rupees(budget)} · ${travelers} traveller(s) · ${styleName}`,`Estimated daily cap: ${rupees(dailyCap)}`,`Transit: ${transitNote}`,"", "Budget breakdown:",...Object.entries(categories).map(([k,v])=>`${labels[k]}: ${rupees(v)} (${(v/percentTotal*100).toFixed(1)}%)`),"",...plan.flatMap(day=>[`Day ${day.number} · ${rupees(day.total)} / ${rupees(day.cap)}`, ...day.items.map(item=>`  ${item.time}: ${item.title} — ${rupees(item.cost)} (running ${rupees(item.running)})`)]),"","Money-saving tips:",...(profile.hacks||data.fallback.hacks).slice(0,5).map(h=>`• ${h}`)].join("\n");
    result.innerHTML=`<div class="planner-results-top">${alert}<p class="planner-transit-note">${transitNote}</p><div class="planner-summary"><div><small>TRIP BUDGET</small><b>${rupees(budget)}</b></div><div><small>DAILY SPENDING CAP</small><b>${rupees(dailyCap)}</b></div><div><small>RESERVED FOR EMERGENCIES</small><b>${rupees(buffer)}</b></div></div></div><section class="planner-output-section"><div class="planner-output-heading"><div><p class="discover-eyebrow">PLACES WORTH THE STOP</p><h3>Important areas in ${escapeHtml(profile.city||destination)}</h3></div><span>Neighborhood groups · open a route in Maps</span></div><div class="planner-area-grid">${keyAreas}</div></section><section class="planner-output-section"><div class="planner-output-heading"><div><p class="discover-eyebrow">YOUR MONEY, PLANNED</p><h3>Budget breakdown</h3></div><span>${days} days · ${travelers} travellers</span></div><div class="budget-breakdown">${allocation}</div><p class="planner-small-note">The intercity rail/bus estimate, when available, sits inside transport. Percentages are calculated against your full budget; amounts add up exactly. Ticketed entries should be paid from the activities allowance; confirm current fees and opening times.</p></section><section class="planner-output-section"><div class="planner-output-heading"><div><p class="discover-eyebrow">A ROUTE YOU CAN FOLLOW</p><h3>Day-by-day plan</h3></div><div class="planner-actions"><button type="button" data-copy-plan>Copy plan</button><button type="button" data-download-plan>Download</button></div></div><div class="planner-itinerary">${itinerary}</div></section><section class="planner-output-section planner-hacks"><div class="planner-output-heading"><div><p class="discover-eyebrow">LOCAL VALUE</p><h3>Save more in ${escapeHtml(profile.city||destination)}</h3></div></div><ul>${hacks}</ul></section>`;
    result.dataset.copyText=copyText;
  }

  function updatePlan(){
    try{buildPlan();result.removeAttribute("data-error");}
    catch(error){result.dataset.error="true";result.innerHTML='<div class="planner-alert is-tight"><b>We could not build this plan.</b><span>Check the destination, budget and trip duration, then try again.</span></div>';}
  }
  form.addEventListener("submit",event=>{event.preventDefault();updatePlan();});
  ["plannerCheapStay","plannerDays","plannerTravelers","plannerStyle"].forEach(id=>$(id).addEventListener("change",updatePlan));
  ["plannerDestination","plannerOrigin","plannerBudget"].forEach(id=>$(id).addEventListener("input",updatePlan));
  result.addEventListener("click",async event=>{
    const copyButton=event.target.closest("[data-copy-plan]");
    const downloadButton=event.target.closest("[data-download-plan]");
    if(copyButton){
      try{await navigator.clipboard.writeText(result.dataset.copyText);copyButton.textContent="Copied";setTimeout(()=>copyButton.textContent="Copy plan",1400);}
      catch{const area=document.createElement("textarea");area.value=result.dataset.copyText;document.body.append(area);area.select();document.execCommand("copy");area.remove();copyButton.textContent="Copied";setTimeout(()=>copyButton.textContent="Copy plan",1400);}
    }
    if(downloadButton){
      const blob=new Blob([result.dataset.copyText],{type:"text/plain;charset=utf-8"});const url=URL.createObjectURL(blob);const link=document.createElement("a");link.href=url;link.download=`${key($("plannerDestination").value||"india-trip").replace(/\s+/g,"-")}-budget-itinerary.txt`;link.click();URL.revokeObjectURL(url);
    }
  });

  window.BudgetPlanner={setDestination(value){$("plannerDestination").value=value;buildPlan();$("budget-planner").scrollIntoView({behavior:"smooth",block:"start"});}};
  updatePlan();
})();
