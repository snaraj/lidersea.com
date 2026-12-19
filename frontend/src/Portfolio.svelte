<script lang="ts">
  import { tick } from 'svelte';
  import portfolio from './portfolio.json';
  import Gallery from './Gallery.svelte';
  import Quote from './Quote.svelte';
  type Project = (typeof portfolio.projects)[number];
  // The origin stamps its serving capability before sending the document.
  // Missing/unknown stamps stay disabled; no media probe or failed requests.
  const mediaEnabled = document.documentElement.getAttribute('data-portfolio-media') === 'enabled';
  let filter = $state('All Work');
  let expanded = $state(false);
  let selected = $state<Project | undefined>(undefined);
  let opener = $state<HTMLButtonElement>();
  let reference = $state('');
  let failed = $state<string[]>([]);
  const filtered = $derived(portfolio.projects.filter((project) => filter === 'All Work' || project.category === filter));
  const visible = $derived(expanded ? filtered : filtered.slice(0, 9));
  function openProject(project: Project, button: HTMLButtonElement): void { opener = button; selected = project; }
  async function quoteFor(project: Project): Promise<void> {
    reference = project.title; selected = undefined;
    await tick(); document.getElementById('quote-name')?.focus();
  }
</script>

<section class="profile" aria-labelledby="page-title">
  <div class="profile-copy"><p class="eyebrow">Family-owned marine craftsmanship</p><h1 id="page-title">Fiberglass. <br />Paint. <br />Custom.</h1></div>
  <div class="profile-actions"><a class="button" href="#quote">Request a quote</a><a class="quiet-button" href="tel:{portfolio.primaryTel}">Call us</a></div>
  <p class="profile-location">{portfolio.coverage}</p>
  {#if mediaEnabled}
      <div class="filters" role="group" aria-label="Filter work by type">{#each portfolio.filters as option}<button type="button" aria-pressed={filter === option} onclick={() => { filter = option; expanded = false; }}>{option}</button>{/each}</div>
  {/if}
</section>
<div class="feed-layout">
  <aside class="side-note" aria-labelledby="about-title"><p class="eyebrow">Behind the work</p><h2 id="about-title">A family business.</h2><p>Marine experience since 1996.<br />LIDER SEA since 2000.</p><h3>We come to the project.</h3><p>{portfolio.mobile}</p><a href="tel:{portfolio.primaryTel}">Talk about your project</a></aside>
  <section class="feed" id="work" aria-labelledby="work-title">
    <div class="feed-heading"><h2 id="work-title">The portfolio wall</h2><p>Open a tile. See the gallery.</p></div>
    {#if mediaEnabled}

      <p class="screen-reader-only" role="status">Showing {visible.length} of {filtered.length} galleries. {filter}.</p>
      <div class="project-grid">
        {#each visible as project (project.id)}
          <button class="project-card" type="button" data-project={project.id} aria-label="View {project.title}" onclick={(event) => openProject(project, event.currentTarget)}>
            <span class="project-image">{#if failed.includes(project.id)}<span class="image-unavailable">Photo unavailable<br />Open gallery</span>{:else}<img src={project.cover.thumbnail} alt={project.cover.alt} width={project.cover.thumbnailWidth} height={project.cover.thumbnailHeight} loading="lazy" decoding="async" onerror={() => (failed = [...failed, project.id])} />{/if}{#if project.videos.length}<span class="video-badge">{project.videos.length} {project.videos.length === 1 ? 'video' : 'videos'}</span>{/if}</span>
            <span class="project-caption"><span class="project-category">{project.category}</span><span class="project-title">{project.title}</span><span class="project-count">{project.photos.length} {project.photos.length === 1 ? 'photo' : 'photos'}</span></span>
          </button>
        {/each}
      </div>
      {#if filtered.length > 9}<button class="quiet-button show-more" type="button" aria-expanded={expanded} onclick={() => (expanded = !expanded)}>{expanded ? 'Show less work' : 'View more work'}</button>{/if}
    {:else}<div class="media-unavailable" role="status"><h3>Work galleries are unavailable right now.</h3><p>Contact us to discuss your project and examples of our work.</p><a class="button" href="#quote">Tell us about your project</a></div>{/if}
  </section>
</div>
<section class="contact" id="quote" aria-labelledby="quote-title">
  <div class="contact-copy"><p class="eyebrow">Start a conversation</p><h2 id="quote-title">What are you<br />working on?</h2><p>Tell us about your boat,<br />the work and the location.</p><address><a href="tel:{portfolio.primaryTel}"><span>Maryland &amp; Mid-Atlantic</span>{portfolio.primaryPhone}</a><a href="tel:{portfolio.floridaTel}"><span>Florida</span>{portfolio.floridaPhone}</a><a href="mailto:{portfolio.email}">{portfolio.email}</a></address></div>
  <Quote bind:reference />
</section>
{#if selected && opener}<Gallery project={selected} {opener} close={() => (selected = undefined)} quote={quoteFor} />{/if}
