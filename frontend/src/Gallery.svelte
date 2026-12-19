<script lang="ts">
  import { onMount } from 'svelte';
  import type portfolio from './portfolio.json';
  type Project = (typeof portfolio.projects)[number];
  let { project, opener, close, quote }: { project: Project; opener: HTMLButtonElement; close: () => void; quote: (project: Project) => void } = $props();
  let dialog: HTMLDialogElement;
  let closeButton: HTMLButtonElement;
  let player = $state<HTMLVideoElement | undefined>(undefined);
  let position = $state(0);
  let unavailable = $state(false);
  const total = $derived(project.photos.length + project.videos.length);
  const photo = $derived(project.photos[position]);
  const video = $derived(project.videos[position - project.photos.length]);
  function stopVideo(): void {
    if (!player) return;
    player.pause(); player.removeAttribute('src'); player.load();
  }
  onMount(() => {
    position = Math.max(0, project.photos.findIndex((item) => item.src === project.cover.src));
    dialog.showModal(); closeButton.focus();
    return () => {
      stopVideo();
      // Safari need not focus pointer-clicked buttons. Restore the explicit
      // initiating element, never document.activeElement as a proxy.
      opener.focus();
    };
  });
  function select(index: number): void {
    const next = (index + total) % total;
    if (next === position) return;
    stopVideo(); unavailable = false; position = next;
  }
  function dismiss(): void { stopVideo(); close(); }
</script>

<dialog class="gallery-dialog" bind:this={dialog} onclose={dismiss} aria-labelledby="gallery-title" aria-describedby="gallery-description">
  <div class="gallery-heading"><div><p class="eyebrow">{project.category}</p><h2 id="gallery-title">{project.title}</h2></div><button class="quiet-button" type="button" bind:this={closeButton} onclick={() => dialog.close()}>Close</button></div>
  <p class="gallery-description" id="gallery-description">{project.description}</p>
  {#if project.videos.length}<div class="gallery-switches" role="group" aria-label="Photos and videos"><button class="quiet-button" type="button" aria-pressed={Boolean(photo)} onclick={() => select(0)}>Photos</button>{#each project.videos as item, index (item.src)}<button class="quiet-button" type="button" aria-pressed={position === project.photos.length + index} onclick={() => select(project.photos.length + index)}>Video {index + 1}</button>{/each}</div>{/if}
  <div class="gallery-stage">
    {#if unavailable}<p role="status">This {video ? 'video' : 'photo'} is unavailable right now. Try another item or contact us about the work.</p>
    {:else}{#key position}
      {#if photo}<img src={photo.src} alt={photo.alt} width={photo.width} height={photo.height} onerror={() => (unavailable = true)} />
      {:else if video}
        <!-- svelte-ignore a11y_media_has_caption (Source worksite clips have no reviewed captions; the limitation is stated below the player.) -->
        <video bind:this={player} src={video.src} controls playsinline preload="none" width={video.width} height={video.height} aria-label={video.title} onerror={() => (unavailable = true)}>Your browser cannot play this video.</video>
      {/if}
    {/key}{/if}
  </div>
  <div class="gallery-pagination"><button type="button" class="quiet-button" onclick={() => select(position - 1)} disabled={total < 2}>Previous</button><p aria-live="polite">{position + 1} / {total}{video ? ' · Video' : ''}</p><button type="button" class="quiet-button" onclick={() => select(position + 1)} disabled={total < 2}>Next</button></div>
  <p class="gallery-caption">{photo?.caption || (video ? video.title : photo?.alt)}</p>
  {#if video}<p class="form-note">Worksite video. Captions are not available.</p>{/if}
  <div class="gallery-thumbnails" role="group" aria-label="Gallery photos">{#each project.photos as item, index (item.src)}<button type="button" aria-label="Show photo {index + 1}: {item.alt}" aria-pressed={position === index} onclick={() => select(index)}><img src={item.thumbnail} alt="" width={item.thumbnailWidth} height={item.thumbnailHeight} loading="lazy" /></button>{/each}</div>
  <button class="button gallery-quote" type="button" onclick={() => { stopVideo(); quote(project); }}>Ask about similar work</button>
</dialog>
