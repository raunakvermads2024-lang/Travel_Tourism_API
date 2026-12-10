(() => {
  const places = window.DISCOVERY_PLACES || [];
  let googleLive = [];
  const regions=["Andhra Pradesh","Arunachal Pradesh","Assam","Bihar","Chhattisgarh","Goa","Gujarat","Haryana","Himachal Pradesh","Jharkhand","Karnataka","Kerala","Madhya Pradesh","Maharashtra","Manipur","Meghalaya","Mizoram","Nagaland","Odisha","Punjab","Rajasthan","Sikkim","Tamil Nadu","Telangana","Tripura","Uttar Pradesh","Uttarakhand","West Bengal","Andaman and Nicobar Islands","Chandigarh","Dadra and Nagar Haveli and Daman and Diu","Delhi","Jammu and Kashmir","Ladakh","Lakshadweep","Puducherry"];
  const commonCities=["Ahmedabad","Amritsar","Bengaluru","Bangalore","Bhopal","Bhubaneswar","Chandigarh","Chennai","Coimbatore","Dehradun","Delhi","Guwahati","Hyderabad","Indore","Jaipur","Jodhpur","Kochi","Kolkata","Lucknow","Madurai","Manali","Mumbai","Mysuru","Mysore","Nagpur","New Delhi","Pune","Rishikesh","Srinagar","Surat","Thiruvananthapuram","Udaipur","Varanasi","Visakhapatnam"];
  const $ = (id) => document.getElementById(id);
  const form = $("discoverForm");
  const input = $("discoverQuery");
  const grid = $("discoverGrid");
  const status = $("discoverStatus");
  const count = $("discoverCount");
  const modal = $("placeModal");
  const modalContent = $("placeModalContent");
  const radiusSelect = $("discoverRadius");
  let filter = "all";
  let origin = null;
  let lastQuery = "";
  const savedKey = "explore-india-favorites-v1";
  const userReviewKey = "explore-india-reviews-v1";
  const saved = readStore(savedKey, []);
  const userReviews = readStore(userReviewKey, {});
  const freePhotoRequests = new Map();
  const esc = value => String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));
  const img = (id, width=900) => `https://images.unsplash.com/${id || "photo-1500530855697-b586d89ba3ee"}?auto=format&fit=crop&w=${width}&q=82`;
  function readStore(key, fallback) { try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch (_) { return fallback; } }
  function tokens(text) { return String(text || "").toLowerCase().normalize("NFKD").replace(/[^\p{L}\p{N}\s-]/gu," ").split(/\s+/).filter(w => w.length > 2 && !["the","and","for","near","from","with","best","places","place","show","find","in","me","around","any","good","top","visit","beautiful","spot","spots"].includes(w)); }
  function distanceKm(lat1, lon1, lat2, lon2) { const rad=n=>n*Math.PI/180, dlat=rad(lat2-lat1), dlon=rad(lon2-lon1), a=Math.sin(dlat/2)**2+Math.cos(rad(lat1))*Math.cos(rad(lat2))*Math.sin(dlon/2)**2; return 6371.0088*2*Math.atan2(Math.sqrt(a),Math.sqrt(1-a)); }
  function getReviews(place) { return [...(userReviews[place.id] || []), ...(place.reviewsPreview || []).map((item,i)=>typeof item==="string"?({name:["Aarav S.","Meera K."][i%2],rating:5,date:"Sample preview",text:item,preview:true}):({...item,preview:true}))]; }
  function matches(place, query) {
    if (filter === "tourist" && place.kind !== "tourist") return false;
    if (filter === "restaurant" && place.kind !== "restaurant") return false;
    if (filter === "heritage" && !/(heritage|temple|palace|monument|unesco|spiritual)/i.test(`${place.category} ${place.tags?.join(" ")}`)) return false;
    if (filter === "nature" && !/(nature|hill|mountain|beach|waterfall|wildlife)/i.test(`${place.category} ${place.tags?.join(" ")}`)) return false;
    if (filter === "food" && place.kind !== "restaurant") return false;
    if (origin && place.lat != null && place.lng != null && distanceKm(origin.lat,origin.lng,place.lat,place.lng) > Number(radiusSelect.value)) return false;
    const words = tokens(query);
    if (!words.length) return true;
    const haystack = `${place.name} ${place.city} ${place.state} ${place.kind} ${place.category} ${place.summary} ${place.tags?.join(" ")} ${place.cuisine || ""} ${place.dishes?.join(" ") || ""} ${place.highlights?.join(" ") || ""}`.toLowerCase();
    // If a city/state is named, keep every match from that region; otherwise
    // match the topic words so natural phrases such as "quiet nature" work.
    const locationWords = words.filter(w => `${place.city} ${place.state}`.toLowerCase().includes(w));
    if (!locationWords.length && words.some(w => places.some(p => `${p.city} ${p.state}`.toLowerCase().includes(w)))) return false;
    const topicWords=words.filter(w=>!locationWords.includes(w));
    return topicWords.length ? topicWords.some(word => haystack.includes(word) || haystack.includes(word.replace(/s$/, ""))) : true;
  }
  function card(place) {
    const live = Boolean(place.source);
    const liveLabel = place.source === "Google Places (live)" ? "GOOGLE · LIVE" : place.source === "Mappls (live)" ? "MAPPLS · LIVE" : live ? "DIRECTORY · LIVE" : place.kind === "restaurant" ? "FOOD & DRINK" : "PLACES TO GO";
    const reviewLabel = place.source === "Google Places (live)" ? "Google reviews" : live ? "directory reviews" : "sample reviews";
    const distance = origin && place.lat != null ? `${distanceKm(origin.lat,origin.lng,place.lat,place.lng).toFixed(1)} km` : "";
    const price = place.cost || place.fee || place.price || "Details inside";
    const isSaved = saved.includes(place.id);
    const mainImg = place.photos?.[0] || img(place.image, 760);
    const photoCredit = place._commonsPhoto ? `<div class="photo-attribution"><a href="${esc(place._commonsPhoto.source_url)}" target="_blank" rel="noopener noreferrer">Photo: ${esc(place._commonsPhoto.author)}</a> · <a href="${esc(place._commonsPhoto.license_url)}" target="_blank" rel="noopener noreferrer">${esc(place._commonsPhoto.license)}</a></div>` : "";
    return `<article class="discovery-card" data-open-place="${esc(place.id)}" tabindex="0" role="button" aria-label="View ${esc(place.name)} details">
      <div class="discovery-cover"><img src="${esc(mainImg)}" alt="${esc(place.name)}" loading="lazy"><span class="discovery-kind">${liveLabel}</span><button class="favorite-button ${isSaved ? "is-saved" : ""}" type="button" data-favorite="${esc(place.id)}" aria-label="${isSaved ? "Remove from" : "Save to"} favourites">${isSaved ? "♥" : "♡"}</button>${distance ? `<span class="discovery-distance">${distance}</span>` : ""}${photoCredit}</div>
      <div class="discovery-card-body"><div class="discovery-card-kicker">${esc(place.city || place.address || "India")} ${place.state ? `<span>·</span> ${esc(place.state)}` : ""}${place.source === "Mappls (live)" ? " · Map data © Mappls" : ""}</div><div class="discovery-card-title"><h4>${esc(place.name)}</h4><span class="rating-chip">★ ${esc(place.rating || "New")}</span></div><p class="discovery-card-summary">${esc(place.summary)}</p><div class="discovery-card-tags">${(place.tags||[]).slice(0,3).map(tag=>`<span>${esc(tag)}</span>`).join("")}</div><div class="discovery-card-meta"><span>◷ ${live && place.open_now!=null ? (place.open_now?"Open now":"Closed now") : "Verify today's hours"}</span><span>${esc(price)}</span></div><div class="discovery-card-foot"><span>★ ${esc(place.rating || "—")} <small>(${Number(place.reviews||0).toLocaleString()} ${reviewLabel})</small></span><span>View details <b>↗</b></span></div></div></article>`;
  }
  function skeletons() { grid.innerHTML = Array.from({length:6},()=>'<div class="discovery-skeleton"><div></div><span></span><span></span><span></span></div>').join(""); }
  function normalizeLive(results, knownLocation) {
    return (results || []).map(p=>({...p,city:p.city||knownLocation?.city||"",state:p.state||knownLocation?.state||"",summary:p.summary||p.address||"Live place listing",photos:p.photos||[],reviewsPreview:p.reviewsPreview||[],source:p.source||"Google Places (live)"}));
  }
  function normalizeDirectory(results) {
    return (results||[]).map(p=>{const tags=[...(p.category_tags||[]),...(p.vibe_tags||[])];const restaurant=/restaurant|cafe|food|street food|dhaba/i.test(tags.join(" "));return {...p,id:`directory-${p.id}`,kind:restaurant?"restaurant":"tourist",category:tags.slice(0,2).join(" · ")||"India discovery",tags,lat:p.latitude,lng:p.longitude,rating:p.rating||0,reviews:p.review_count||0,summary:p.description||p.famous_for||"A destination in the Explore India directory.",fee:p.entry_fee?`₹${p.entry_fee}`:"",hours:p.opening_hours,closed_days:p.closed_days,best:p.best_months,fee_details:p.fee_details,transport_options:p.transport_options,highlights:p.nearby_itinerary?.map(x=>x.name)||[],photos:[],source:"India directory"};});
  }
  function render(query=lastQuery) {
    lastQuery = query;
    const uniqueCards=new Set();
    const found=[...googleLive,...places].filter(place=>{if(!matches(place,query))return false;const key=`${place.name.toLowerCase()}|${(place.city||"").toLowerCase()}`;if(uniqueCards.has(key))return false;uniqueCards.add(key);return true;});
    $("discoverTitle").textContent = query ? `Results for “${query}”` : filter === "all" ? "Discover across India" : "Explore by interest";
    count.textContent = `${found.length} ${found.length === 1 ? "place" : "places"}${googleLive.length ? " · live + guide" : " · guide"}`;
    status.textContent = origin ? `Nearby search within ${radiusSelect.value} km · indexed directory and guide results${googleLive.length ? " included" : "; configure a live places API for extra coverage"}.` : googleLive.length ? "Indexed and live place results appear before the curated guide." : "Browse the sample guide or search by city, state, food, nature or heritage.";
    grid.innerHTML = found.length ? found.map(card).join("") : `<div class="discover-empty"><span>⌕</span><h4>No matches in the sample guide yet</h4><p>Try another city or category. Live Google Places or Mappls results appear after an API key is configured.</p></div>`;
    hydrateFreePhotos(found);
  }
  function hydrateFreePhotos(found) {
    for (const place of found) {
      if (place.photos?.length || place._commonsPhoto || freePhotoRequests.has(place.id)) continue;
      const params = new URLSearchParams({name: place.name, city: place.city || "", state: place.state || ""});
      const request = fetch(`/api/discovery/free-photo?${params}`, {signal: AbortSignal.timeout(12000)})
        .then(response => response.ok ? response.json() : null)
        .then(data => {
          const photo = data?.photo;
          if (!photo?.url) return;
          place._commonsPhoto = photo;
          place.photos = [photo.url];
          const cardEl = [...grid.querySelectorAll("[data-open-place]")].find(el => el.dataset.openPlace === place.id);
          if (cardEl) {
            const image = cardEl.querySelector(".discovery-cover>img");
            if (image) image.src = photo.url;
            const credit = document.createElement("div");
            credit.className = "photo-attribution";
            credit.innerHTML = `<a href="${esc(photo.source_url)}" target="_blank" rel="noopener noreferrer">Photo: ${esc(photo.author)}</a> · <a href="${esc(photo.license_url)}" target="_blank" rel="noopener noreferrer">${esc(photo.license)}</a>`;
            cardEl.querySelector(".discovery-cover")?.append(credit);
          }
          if (modal.classList.contains("open") && modalContent.querySelector("#reviewForm")?.dataset.reviewPlace === place.id) openDetails(place.id);
        })
        .catch(() => {});
      freePhotoRequests.set(place.id, request);
    }
  }
  function toggleFavorite(id) { const i=saved.indexOf(id); if(i>=0)saved.splice(i,1);else saved.push(id); localStorage.setItem(savedKey,JSON.stringify(saved)); render(); }
  function specialtyMarkup(place) {
    const experience=window.TRAVEL_EXPERIENCES;
    if(!experience)return "";
    const city=String(place.city||"").toLowerCase();
    const profile=Object.values(experience.destinations).find(item=>city.includes(item.city.toLowerCase()))||experience.fallback;
    const categories=Object.entries(experience.categories);
    const tabs=categories.map(([key,item],index)=>`<button type="button" role="tab" aria-selected="${index===0}" data-specialty-tab="${key}">${item.icon} ${esc(item.label)}</button>`).join("");
    const panels=categories.map(([key,item],index)=>{
      const entries=profile.specialties[key]||[];
      const cards=entries.map(entry=>`<article class="specialty-card"><div><span class="specialty-category">${esc(item.label)}</span><span class="specialty-badges">${entry.giTagged?'<b>GI tagged</b> ':''}<span class="specialty-cost">${esc(entry.costTier)}</span></span></div><h4>${esc(entry.title)}</h4><p>${esc(entry.description)}</p><small><b>Why it's famous</b> · ${esc(entry.famous)}</small>${entry.where?`<small><b>Local find</b> · ${esc(entry.where)}</small>`:""}${entry.bestSeason?`<small><b>Best season</b> · ${esc(entry.bestSeason)}</small>`:""}<footer><span>${esc(entry.price)}</span><b>${esc(entry.costTier)}</b></footer></article>`).join("");
      return `<div class="specialty-panel" role="tabpanel" data-specialty-panel="${key}" ${index===0?"":"hidden"}>${cards}</div>`;
    }).join("");
    const destinationValue=[place.name,place.city,place.state].filter(Boolean).join(", ");
    return `<section class="destination-specialties"><div class="specialty-heading"><div><p class="discover-eyebrow">TASTE, MAKE, EXPERIENCE</p><h3>What makes ${esc(place.city||profile.city||"this place")} special</h3></div><span>Local starter guide · confirm current prices</span></div><div class="specialty-tabs" role="tablist" aria-label="Local specialties">${tabs}</div>${panels}<a class="specialty-plan-link" href="#budget-planner" data-plan-destination="${esc(destinationValue)}">Plan a budget trip here <span>↗</span></a></section>`;
  }
  function openDetails(id, selectedPhoto=0) {
    const p=[...googleLive,...places].find(place=>place.id===id); if(!p)return;
    const fallbackGallery=p.kind==="restaurant"?[p.image,"photo-1541544741938-0af808871cc0","photo-1555396273-367ea4eb4db5","photo-1414235077428-338989a2e8c0"]:[p.image,"photo-1464822759023-fed622ff2c3b","photo-1470770841072-f978cf4d019e","photo-1511818966892-d7d671e672a2"];
    const gallery=[...(p.photos||[]), ...fallbackGallery.filter(Boolean).map(photo=>img(photo,1100))].slice(0,4);
    const photo=Math.min(selectedPhoto,gallery.length-1);
    const reviews=getReviews(p);
    const contactLinks=[p.phone?`<a href="tel:${esc(p.phone)}">${esc(p.phone)}</a>`:"",p.website&&/^https:\/\//i.test(p.website)?`<a href="${esc(p.website)}" target="_blank" rel="noopener noreferrer">Official website ↗</a>`:""].filter(Boolean).join(" · ")||"See official listing";
    const reviewCards=reviews.map(r=>`<article class="review-card"><div class="review-avatar">${esc((r.name||"T").slice(0,1).toUpperCase())}</div><div><div class="review-heading"><b>${esc(r.name)}</b><span>${"★".repeat(Math.max(1,Math.min(5,Number(r.rating)||5)))} <small>${esc(r.date || "Recently")}${r.preview ? " · sample" : " · visitor"}</small></span></div><p>${esc(r.text)}</p></div></article>`).join("");
    const ratingCounts=[5,4,3,2,1].map(stars=>reviews.filter(review=>Number(review.rating)===stars).length);const ratingTotal=Math.max(1,ratingCounts.reduce((sum,n)=>sum+n,0));const starBars=[5,4,3,2,1].map((stars,i)=>{const percent=Math.round(ratingCounts[i]/ratingTotal*100);return `<div class="rating-row"><span>${stars} ★</span><div><i style="width:${percent}%"></i></div><small>${percent}%</small></div>`;}).join("");
    const directions=p.lat!=null?`https://www.google.com/maps/dir/?api=1&destination=${p.lat},${p.lng}`:`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(p.name+" "+p.city)}`;
    const commonsCredit = p._commonsPhoto && photo === 0 ? `Wikimedia Commons · <a href="${esc(p._commonsPhoto.source_url)}" target="_blank" rel="noopener noreferrer">${esc(p._commonsPhoto.author)}</a> · <a href="${esc(p._commonsPhoto.license_url)}" target="_blank" rel="noopener noreferrer">${esc(p._commonsPhoto.license)}</a>` : "Illustrative image · sample guide";
    modalContent.innerHTML=`<div class="modal-gallery"><img id="modalHeroImage" src="${esc(gallery[photo])}" alt="${esc(p.name)} photo ${photo+1}"><div class="gallery-thumbs">${gallery.map((url,i)=>`<button type="button" data-photo="${i}" class="${i===photo?"selected":""}"><img src="${esc(url)}" alt="Photo ${i+1}"></button>`).join("")}</div><span class="sample-photo-note">${commonsCredit}</span></div><div class="modal-main"><div class="modal-title-row"><div><p class="discover-eyebrow">${esc(p.category)} · ${esc(p.city)}, ${esc(p.state)}</p><h2 id="modalTitle">${esc(p.name)}</h2><p class="modal-rating">★ ${esc(p.rating)} <span>${Number(p.reviews||0).toLocaleString()} ${p.source==="Google Places (live)"?"Google ratings":p.source==="Mappls (live)"?"no provider rating":"sample ratings"}</span></p></div><button type="button" class="favorite-button modal-fav ${saved.includes(p.id)?"is-saved":""}" data-favorite="${esc(p.id)}">${saved.includes(p.id)?"♥":"♡"}</button></div><p class="modal-summary">${esc(p.summary)}</p><div class="modal-tags">${(p.tags||[]).map(t=>`<span>${esc(t)}</span>`).join("")}</div><div class="modal-info-grid"><div><small>ADDRESS</small><span>${esc(p.address||`${p.city||""}, ${p.state||""}, India`)}</span></div><div><small>HOURS</small><span>${esc(p.hours||"Please confirm locally")}</span></div><div><small>${p.kind==="restaurant"?"AVERAGE COST FOR TWO":"ENTRY & TICKETS"}</small><span>${esc(p.cost||p.fee||p.price||"Please confirm locally")}</span></div><div><small>${p.kind==="restaurant"?"CUISINE":"BEST TIME TO VISIT"}</small><span>${esc(p.cuisine||p.best||"See local guidance")}</span></div><div><small>${p.kind==="restaurant"?"MUST-TRY":"SUGGESTED DURATION"}</small><span>${esc((p.dishes||[]).join(", ")||p.duration||"Plan at your pace")}</span></div><div><small>CONTACT &amp; WEBSITE</small><span>${contactLinks}</span></div></div>${p.highlights?.length?`<section class="modal-section"><h3>${p.kind==="restaurant"?"What to try":"Highlights"}</h3><div class="detail-chips">${p.highlights.map(x=>`<span>${esc(x)}</span>`).join("")}</div></section>`:""}${p.dining?.length||p.diet?.length?`<section class="modal-section"><h3>Dining & dietary</h3><p>${esc([...(p.dining||[]),...(p.diet||[])].join(" · "))}</p></section>`:""}${p.tips?.length?`<section class="modal-section"><h3>Know before you go</h3><ul class="tip-list">${p.tips.map(t=>`<li>${esc(t)}</li>`).join("")}</ul></section>`:""}<a class="directions-button" href="${esc(p.maps_url||directions)}" target="_blank" rel="noopener noreferrer">Get directions <span>↗</span></a><section class="reviews-section"><div class="reviews-title"><div><p class="discover-eyebrow">TRAVELLER NOTES</p><h3>Ratings &amp; reviews</h3></div><span class="sample-disclaimer">${p.source==="Google Places (live)"?"Google reviews · visitor submissions":p.source==="Mappls (live)"?"Mappls place data - no ratings provided":"Sample previews · not verified"}</span></div><div class="rating-overview"><div class="rating-big">${esc(p.rating||"—")}<span>★</span><small>${p.source==="Google Places (live)"?"Google score":p.source==="Mappls (live)"?"No provider rating":"sample score"}</small></div><div class="rating-bars">${starBars}<small class="rating-breakdown-note">Distribution among displayed reviews</small></div></div><div class="review-list">${reviewCards||"<p>No reviews yet. Be the first to share a visit.</p>"}</div><form id="reviewForm" class="review-form" data-review-place="${esc(p.id)}"><h4>Share your visit</h4><div class="review-form-row"><input name="name" maxlength="50" placeholder="Your name" required><label>Rating <select name="rating" aria-label="Rating"><option value="5">★★★★★</option><option value="4">★★★★</option><option value="3">★★★</option><option value="2">★★</option><option value="1">★</option></select></label></div><textarea name="comment" maxlength="800" placeholder="What should other travellers know?" required></textarea><button type="submit">Post review</button><small>Saved in this browser only. Reviews are visitor submissions, not verified.</small></form></section></div>`;
    modalContent.querySelector(".modal-main")?.insertAdjacentHTML("beforeend",specialtyMarkup(p));
    modal.classList.add("open"); modal.setAttribute("aria-hidden","false"); document.body.classList.add("modal-open"); $("modalHeroImage").src=gallery[photo];
    const optionalDetails=[["Weekly closure",p.closed_days],["Best season",p.best_months],["Ideal time",p.ideal_time],["Crowd level",p.crowd_level],["Nearest railway station",p.railway_station],["Nearest airport",p.airport],["Local transport",Array.isArray(p.transport_options)?p.transport_options.join(", "):p.transport_options],["Wheelchair access",p.wheelchair_accessible],["Parking",p.parking_available],["Fee breakdown",p.fee_details&&Object.keys(p.fee_details).length?Object.entries(p.fee_details).map(([k,v])=>`${k}: ${v}`).join(" · "):""]].filter(([,value])=>value);
    if(optionalDetails.length){const extended=document.createElement("div");extended.className="modal-info-grid optional-info-grid";extended.innerHTML=optionalDetails.map(([label,value])=>`<div><small>${esc(label)}</small><span>${esc(value)}</span></div>`).join("");modalContent.querySelector(".modal-info-grid").after(extended);}
    const nearby=places.filter(other=>other.id!==p.id&&p.lat!=null&&p.lng!=null&&other.lat!=null&&other.lng!=null&&distanceKm(p.lat,p.lng,other.lat,other.lng)<=3).sort((a,b)=>distanceKm(p.lat,p.lng,a.lat,a.lng)-distanceKm(p.lat,p.lng,b.lat,b.lng)).slice(0,3);
    const directionsButton=modalContent.querySelector(".directions-button");
    if(nearby.length)directionsButton.insertAdjacentHTML("beforebegin",`<section class="modal-section nearby-ideas"><h3>More nearby · within 3 km</h3><div>${nearby.map(item=>`<button type="button" data-open-place="${esc(item.id)}"><b>${esc(item.name)}</b><small>${esc(item.city)} · ${distanceKm(p.lat,p.lng,item.lat,item.lng).toFixed(1)} km</small></button>`).join("")}</div></section>`);
    if(p.lat!=null&&p.lng!=null){directionsButton.insertAdjacentHTML("beforebegin",'<div class="detail-weather" id="detailWeather">Checking current weather and air quality…</div>');fetch(`/api/weather?lat=${p.lat}&lon=${p.lng}`).then(response=>response.ok?response.json():null).then(data=>{const box=$("detailWeather");if(!box||!data||modalContent.querySelector("#reviewForm")?.dataset.reviewPlace!==p.id)return;const w=data.weather||{},air=data.air_quality||{};const facts=[];if(w.temperature_2m!=null)facts.push(`${w.temperature_2m}°C`);if(w.relative_humidity_2m!=null)facts.push(`${w.relative_humidity_2m}% humidity`);if(air.us_aqi!=null)facts.push(`US AQI ${air.us_aqi}`);if(air.pm2_5!=null)facts.push(`PM2.5 ${air.pm2_5} μg/m³`);box.textContent=facts.length?`Current conditions nearby · ${facts.join(" · ")} · Open-Meteo`:"Current conditions are unavailable";}).catch(()=>{const box=$("detailWeather");if(box&&modalContent.querySelector("#reviewForm")?.dataset.reviewPlace===p.id)box.textContent="Current conditions are unavailable";});}
    if(p.source==="Google Places (live)"&&!p.detailsLoaded){p.detailsLoaded=true;fetch(`/api/discovery/place/${encodeURIComponent(p.id)}`).then(response=>response.ok?response.json():null).then(detail=>{if(!detail)return;p.phone=detail.nationalPhoneNumber||p.phone;p.website=detail.websiteUri||p.website;p.hours=(detail.regularOpeningHours?.weekdayDescriptions||[]).join(" · ")||p.hours;p.address=detail.formattedAddress||p.address;p.maps_url=detail.googleMapsUri||p.maps_url;p.photos=(detail.photoUrls||p.photos);if(detail.reviews?.length)p.reviewsPreview=detail.reviews.map(r=>({name:r.authorAttribution?.displayName||"Google reviewer",rating:r.rating||5,date:r.relativePublishTimeDescription||"Google review",text:r.text?.text||""})).filter(r=>r.text);if(modal.classList.contains("open")&&modalContent.querySelector("#reviewForm")?.dataset.reviewPlace===p.id)openDetails(p.id,photo);}).catch(()=>{});}
  }
  form.addEventListener("submit",async e=>{
    e.preventDefault(); const query=input.value.trim(); if(!query)return;
    status.textContent="Searching the India guide and live places…"; googleLive=[]; skeletons();
    await new Promise(resolve=>window.setTimeout(resolve,180)); render(query);
    const lowered=query.toLowerCase();
    const stateName=regions.find(name=>lowered.includes(name.toLowerCase()));
    const stateMatch=stateName?{state:stateName,city:""}:null;
    const cityMatch=places.find(p=>lowered.includes(p.city.toLowerCase()))||commonCities.map(city=>({city,state:""})).find(p=>lowered===p.city.toLowerCase());
    const phraseLocation=query.match(/\b(?:in|near|around)\s+([\p{L}][\p{L}\s.'-]{1,50})$/iu)?.[1]?.trim();
    const searchCity=phraseLocation||cityMatch?.city||"";
    const knownLocation=stateMatch||cityMatch||null;
    const params=new URLSearchParams({q:query,radius_km:radiusSelect.value});
    if(stateMatch)params.set("state",stateMatch.state);else if(searchCity)params.set("city",searchCity);
    if(origin){params.set("lat",origin.lat);params.set("lon",origin.lng);}
    const apiCalls=[];
    apiCalls.push(fetch(`/api/search?${params}&include_google=false`,{signal:AbortSignal.timeout(12000)}).then(r=>r.ok?r.json():null).then(data=>{if(data?.results?.length)googleLive.push(...normalizeDirectory(data.results));}).catch(()=>{}));
    const liveParams=new URLSearchParams({q:query,radius_km:radiusSelect.value});
    if(searchCity)liveParams.set("city",searchCity);
    if(origin){liveParams.set("lat",origin.lat);liveParams.set("lon",origin.lng);}
    apiCalls.push(fetch(`/api/discovery/live?${liveParams}`,{signal:AbortSignal.timeout(12000)}).then(r=>r.ok?r.json():null).then(data=>{if(data?.results?.length)googleLive.push(...normalizeLive(data.results,knownLocation));}).catch(()=>{}));
    apiCalls.push(fetch(`/api/discovery/mappls?${liveParams}`,{signal:AbortSignal.timeout(12000)}).then(r=>r.ok?r.json():null).then(data=>{if(data?.results?.length)googleLive.push(...normalizeLive(data.results,knownLocation));}).catch(()=>{}));
    if(origin){
      const nearbyParams=new URLSearchParams({lat:origin.lat,lon:origin.lng,radius_km:radiusSelect.value});
      apiCalls.push(fetch(`/api/discovery/nearby?${nearbyParams}`,{signal:AbortSignal.timeout(12000)}).then(r=>r.ok?r.json():null).then(data=>{if(data?.results?.length)googleLive.push(...normalizeLive(data.results,knownLocation));}).catch(()=>{}));
    }
    await Promise.all(apiCalls);
    const unique=new Map(googleLive.map(place=>[place.id,place])); googleLive=[...unique.values()]; render(query);
  });
  document.querySelectorAll(".filter-pill").forEach(button=>button.addEventListener("click",()=>{filter=button.dataset.filter;document.querySelectorAll(".filter-pill").forEach(b=>b.classList.toggle("active",b===button));render(input.value.trim());}));
  radiusSelect.addEventListener("change",()=>render(input.value.trim()));
  grid.addEventListener("click",e=>{if(e.target.closest(".photo-attribution"))return;const fav=e.target.closest("[data-favorite]");if(fav){e.stopPropagation();toggleFavorite(fav.dataset.favorite);return;}const cardEl=e.target.closest("[data-open-place]");if(cardEl)openDetails(cardEl.dataset.openPlace);});
  grid.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.matches("[data-open-place]")){e.preventDefault();openDetails(e.target.dataset.openPlace);}});
  modal.addEventListener("click",e=>{
    const close=e.target.closest("[data-close-modal]");
    if(close){modal.classList.remove("open");modal.setAttribute("aria-hidden","true");document.body.classList.remove("modal-open");return;}
    const specialtyTab=e.target.closest("[data-specialty-tab]");
    if(specialtyTab){const section=specialtyTab.closest(".destination-specialties");section.querySelectorAll("[data-specialty-tab]").forEach(button=>button.setAttribute("aria-selected",String(button===specialtyTab)));section.querySelectorAll("[data-specialty-panel]").forEach(panel=>panel.hidden=panel.dataset.specialtyPanel!==specialtyTab.dataset.specialtyTab);return;}
    const planLink=e.target.closest("[data-plan-destination]");
    if(planLink){e.preventDefault();modal.classList.remove("open");modal.setAttribute("aria-hidden","true");document.body.classList.remove("modal-open");window.BudgetPlanner?.setDestination(planLink.dataset.planDestination);return;}
    const fav=e.target.closest("[data-favorite]");if(fav){toggleFavorite(fav.dataset.favorite);openDetails(fav.dataset.favorite);return;}
    const photo=e.target.closest("[data-photo]");if(photo){const p=[...googleLive,...places].find(x=>modalContent.querySelector("#reviewForm")?.dataset.reviewPlace===x.id);if(p)openDetails(p.id,Number(photo.dataset.photo));return;}
    const nearby=e.target.closest("[data-open-place]");if(nearby)openDetails(nearby.dataset.openPlace);
  });
  modal.addEventListener("submit",e=>{if(e.target.id!=="reviewForm")return;e.preventDefault();const formData=new FormData(e.target),id=e.target.dataset.reviewPlace;const entry={name:String(formData.get("name")).trim(),rating:Number(formData.get("rating")),date:new Intl.DateTimeFormat("en-IN",{dateStyle:"medium"}).format(new Date()),text:String(formData.get("comment")).trim()};if(!entry.name||!entry.text)return;userReviews[id]=[entry,...(userReviews[id]||[])];localStorage.setItem(userReviewKey,JSON.stringify(userReviews));const place=[...googleLive,...places].find(x=>x.id===id);if(place){const previous=Number(place.reviews)||0;place.rating=(((Number(place.rating)||0)*previous+entry.rating)/(previous+1)).toFixed(1);place.reviews=previous+1;}render();openDetails(id);});
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&modal.classList.contains("open")){modal.classList.remove("open");modal.setAttribute("aria-hidden","true");document.body.classList.remove("modal-open");}});
  $("discoverNear").addEventListener("click",()=>{const button=$("discoverNear");if(!navigator.geolocation){status.textContent="Location is not supported here. Search by city instead.";return;}button.disabled=true;status.textContent="Waiting for location permission…";navigator.geolocation.getCurrentPosition(pos=>{origin={lat:pos.coords.latitude,lng:pos.coords.longitude};$("discoverLocation").textContent="Near your current location";button.disabled=false;button.classList.add("selected");if(!input.value.trim())input.value="tourist attractions and restaurants";form.requestSubmit();},()=>{button.disabled=false;status.textContent="Location permission was unavailable. Search by city instead.";},{timeout:10000,maximumAge:120000});});
  const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;$("discoverVoice").addEventListener("click",()=>{if(!Recognition){status.textContent="Voice search is not supported in this browser.";return;}const rec=new Recognition();rec.lang="en-IN";rec.onresult=e=>{input.value=e.results[0][0].transcript;form.requestSubmit();};rec.onerror=()=>{status.textContent="Voice search did not start. Type your search instead.";};rec.start();});
  const assistantForm = $("assistantForm");
  const assistantInput = $("assistantInput");
  const assistantMessages = $("assistantMessages");
  const assistantHistory = [];
  function addAssistantMessage(text, who, extraClass = "") {
    const message = document.createElement("p");
    message.className = `assistant-message assistant-message-${who} ${extraClass}`;
    message.textContent = text;
    assistantMessages.append(message);
    assistantMessages.scrollTop = assistantMessages.scrollHeight;
    return message;
  }
  async function askAssistant(question) {
    const trimmed = question.trim();
    if (!trimmed || assistantForm.dataset.busy === "true") return;
    assistantHistory.push({role:"user",text:trimmed});
    addAssistantMessage(trimmed,"user");
    assistantInput.value = "";
    assistantForm.dataset.busy = "true";
    const submit = assistantForm.querySelector("button[type=submit]");
    submit.disabled = true;
    const pending = addAssistantMessage("Planning a helpful answer…","bot","assistant-message-pending");
    try {
      const response = await fetch("/api/ai/travel-assistant", {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({messages:assistantHistory.slice(-11)}),
        signal:AbortSignal.timeout(45000)
      });
      const data = await response.json().catch(()=>({}));
      if (!response.ok) throw new Error(data.detail || "The assistant could not answer right now.");
      pending.remove();
      const answer = String(data.answer || "I couldn’t prepare a reply just now. Please try again.");
      assistantHistory.push({role:"model",text:answer});
      addAssistantMessage(answer,"bot");
    } catch (error) {
      pending.remove();
      assistantHistory.pop();
      addAssistantMessage(error.name === "TimeoutError" ? "That took too long. Please try again." : error.message,"bot","assistant-message-error");
    } finally {
      assistantForm.dataset.busy = "false";
      submit.disabled = false;
      assistantInput.focus();
    }
  }
  assistantForm.addEventListener("submit", event => {event.preventDefault();askAssistant(assistantInput.value);});
  document.querySelectorAll("[data-assistant-prompt]").forEach(button => button.addEventListener("click", () => askAssistant(button.dataset.assistantPrompt)));
  render("");
})();
