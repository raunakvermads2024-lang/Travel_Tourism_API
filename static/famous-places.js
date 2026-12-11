(() => {
  const destinations = window.FAMOUS_DESTINATIONS || [];
  const byId = new Map(destinations.map(place => [place.id, place]));
  const grid = document.getElementById("famousGrid");
  const directory = document.getElementById("famous-places");
  const stateTabs = document.getElementById("famousStateTabs");
  const count = document.getElementById("famousCount");
  const modal = document.getElementById("famousPlaceModal");
  const modalContent = document.getElementById("famousModalContent");
  if (!grid || !directory || !stateTabs || !modal || !destinations.length) return;

  let selectedState = "all";
  let selectedCategory = "all";
  let currentPlace = null;
  let currentPhotos = [];
  let photoIndex = 0;
  const photoCache = new Map();
  const esc = value => String(value ?? "").replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[char]));

  const states = [...new Set(destinations.map(place => place.state))].sort((a, b) => a.localeCompare(b));
  stateTabs.innerHTML = [{ value: "all", label: "All" }, ...states.map(state => ({ value: state, label: state }))]
    .map((item, index) => `<button type="button" class="famous-state-tab${index === 0 ? " is-active" : ""}" data-state="${esc(item.value)}" aria-pressed="${index === 0}">${esc(item.label)}</button>`)
    .join("");

  function filteredDestinations() {
    return destinations.filter(place =>
      (selectedState === "all" || place.state === selectedState) &&
      (selectedCategory === "all" || place.category === selectedCategory)
    );
  }

  function card(place) {
    const fallback = place.imageUrl || place.imageFallbackUrl || "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1200&q=82";
    const firstPhoto = place.photoGallery?.[0];
    const image = firstPhoto?.url || fallback;
    return `<article class="famous-card" data-famous-open="${esc(place.id)}" tabindex="0" role="button" aria-label="View ${esc(place.name)} details">
      <div class="famous-card-image"><img src="${esc(image)}" alt="${esc(place.name)}" loading="lazy" data-famous-photo="${esc(place.id)}"><span class="famous-category-tag">${esc(place.category)}</span><span class="famous-photo-credit" data-photo-credit="${esc(place.id)}" ${firstPhoto ? "" : "hidden"}>Photo: ${esc(firstPhoto?.author || "")}</span></div>
      <div class="famous-card-body"><p class="famous-card-location">${esc(place.city)} <span>·</span> ${esc(place.state)}</p><h3>${esc(place.name)}</h3><p class="famous-card-description">${esc(place.shortDescription)}</p><span class="famous-card-link">Explore destination <b>↗</b></span></div>
    </article>`;
  }

  function observeCardPhotos() {
    if (!("IntersectionObserver" in window)) return;
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        observer.unobserve(entry.target);
        loadPhotos(entry.target.dataset.famousPhoto);
      }
    }, { rootMargin: "180px" });
    grid.querySelectorAll("img[data-famous-photo]").forEach(image => {
      const place = byId.get(image.dataset.famousPhoto);
      if (place && !place.photoGallery?.length) observer.observe(image);
    });
  }

  async function loadPhotos(id) {
    const place = byId.get(id);
    if (!place || place.photoGallery?.length) return place?.photoGallery || [];
    if (photoCache.has(id)) return photoCache.get(id);
    const pending = fetch(`/api/discovery/free-photos?${new URLSearchParams({name: place.name, city: place.city, state: place.state})}`, {signal: AbortSignal.timeout(14000)})
      .then(response => response.ok ? response.json() : null)
      .then(data => {
        place.photoGallery = data?.photos || [];
        if (place.photoGallery.length) place.imageUrl = place.photoGallery[0].url;
        const image = grid.querySelector(`[data-famous-photo="${CSS.escape(id)}"]`);
        if (image && place.photoGallery.length) image.src = place.photoGallery[0].url;
        const credit = grid.querySelector(`[data-photo-credit="${CSS.escape(id)}"]`);
        if (credit && place.photoGallery.length) {
          const photo = place.photoGallery[0];
          credit.innerHTML = `Photo: <a href="${esc(photo.source_url)}" target="_blank" rel="noopener noreferrer">${esc(photo.author)}</a> · <a href="${esc(photo.license_url)}" target="_blank" rel="noopener noreferrer">${esc(photo.license)}</a>`;
          credit.hidden = false;
        }
        if (currentPlace?.id === id) showModalPhotos(place.photoGallery);
        return place.photoGallery;
      }).catch(() => []);
    photoCache.set(id, pending);
    return pending;
  }

  function render() {
    const visible = filteredDestinations();
    count.textContent = `${visible.length} ${visible.length === 1 ? "place" : "places"}`;
    grid.innerHTML = visible.length ? visible.map(card).join("") : `<div class="famous-empty">No destinations match these filters.</div>`;
    observeCardPhotos();
  }

  function showModalPhotos(photos) {
    if (!currentPlace) return;
    const fallback = currentPlace.imageUrl || currentPlace.imageFallbackUrl;
    currentPhotos = photos?.length ? photos : (currentPlace.photoGallery?.length ? currentPlace.photoGallery : [{url: fallback, author: "Illustrative fallback image · replace with your hosted photo"}]);
    photoIndex = Math.min(photoIndex, currentPhotos.length - 1);
    const photo = currentPhotos[photoIndex];
    const gallery = modalContent.querySelector(".famous-gallery");
    if (!gallery) return;
    gallery.innerHTML = `<img class="famous-gallery-main" src="${esc(photo.url)}" alt="${esc(currentPlace.name)} photograph ${photoIndex + 1}">
      ${currentPhotos.length > 1 ? `<button type="button" class="famous-gallery-arrow is-prev" data-gallery-step="-1" aria-label="Previous photo">‹</button><button type="button" class="famous-gallery-arrow is-next" data-gallery-step="1" aria-label="Next photo">›</button><div class="famous-gallery-thumbs">${currentPhotos.map((item,index)=>`<button type="button" data-gallery-index="${index}" class="${index===photoIndex?"is-current":""}" aria-label="Show photo ${index+1}"><img src="${esc(item.url)}" alt=""></button>`).join("")}</div>` : ""}
      <span class="famous-gallery-credit">${photo.source_url ? `<a href="${esc(photo.source_url)}" target="_blank" rel="noopener noreferrer">${esc(photo.author || "Wikimedia Commons")}</a> · <a href="${esc(photo.license_url || photo.source_url)}" target="_blank" rel="noopener noreferrer">${esc(photo.license || "Photo license")}</a>` : esc(photo.author)}</span>`;
  }

  function openModal(id) {
    const place = byId.get(id);
    if (!place) return;
    currentPlace = place;
    currentPhotos = [];
    photoIndex = 0;
    modalContent.innerHTML = `<div class="famous-modal-gallery famous-gallery"><img class="famous-gallery-main" src="${esc(place.imageUrl || place.imageFallbackUrl)}" alt="${esc(place.name)}"><span class="famous-gallery-credit">Finding freely licensed photos…</span></div>
      <div class="famous-modal-main"><p class="discover-eyebrow">${esc(place.category)} · ${esc(place.city)}, ${esc(place.state)}</p><h2 id="famousModalTitle">${esc(place.name)}</h2><p class="famous-modal-intro">${esc(place.shortDescription)}</p>
      <section class="famous-history"><h3>History &amp; details</h3><p>${esc(place.historyAndDetails)}</p></section>
      <div class="famous-info-grid"><div><small>BEST TIME TO VISIT</small><p>${esc(place.bestTimeToVisit)}</p></div><div><small>ENTRY FEE</small><p>${esc(place.entryFee)}</p></div><div><small>TIMINGS</small><p>${esc(place.timings)}</p></div><div><small>HOW TO REACH</small><p>${esc(place.howToReach)}</p></div></div>
      <a class="famous-official-link" href="${esc(place.officialUrl)}" target="_blank" rel="noopener noreferrer">Check official visitor information <span>↗</span></a></div>`;
    modal.classList.add("is-open");
    modal.setAttribute("aria-hidden", "false");
    document.body.classList.add("modal-open");
    showModalPhotos(place.photoGallery || []);
    if (!place.photoGallery?.length) loadPhotos(id);
  }

  directory.querySelectorAll("[data-state]").forEach(button => button.addEventListener("click", () => {
    selectedState = button.dataset.state;
    directory.querySelectorAll("[data-state]").forEach(item => { const active = item === button; item.classList.toggle("is-active", active); item.setAttribute("aria-pressed", String(active)); });
    render();
  }));
  directory.querySelectorAll("[data-category]").forEach(button => button.addEventListener("click", () => {
    selectedCategory = button.dataset.category;
    directory.querySelectorAll("[data-category]").forEach(item => { const active = item === button; item.classList.toggle("is-active", active); item.setAttribute("aria-pressed", String(active)); });
    render();
  }));
  grid.addEventListener("click", event => {
    if (event.target.closest(".famous-photo-credit")) return;
    const cardElement = event.target.closest("[data-famous-open]");
    if (cardElement) openModal(cardElement.dataset.famousOpen);
  });
  grid.addEventListener("keydown", event => {
    if ((event.key === "Enter" || event.key === " ") && event.target.matches("[data-famous-open]")) { event.preventDefault(); openModal(event.target.dataset.famousOpen); }
  });
  modal.addEventListener("click", event => {
    if (event.target.closest("[data-famous-close]")) {
      modal.classList.remove("is-open"); modal.setAttribute("aria-hidden", "true"); document.body.classList.remove("modal-open"); currentPlace = null; return;
    }
    const step = event.target.closest("[data-gallery-step]");
    const thumb = event.target.closest("[data-gallery-index]");
    if (step) photoIndex = (photoIndex + Number(step.dataset.galleryStep) + currentPhotos.length) % currentPhotos.length;
    else if (thumb) photoIndex = Number(thumb.dataset.galleryIndex);
    else return;
    showModalPhotos(currentPhotos);
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && modal.classList.contains("is-open")) modal.querySelector("[data-famous-close]").click();
  });
  render();
})();
