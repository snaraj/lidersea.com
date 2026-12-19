<script lang="ts">
  import { prepareQuote, services } from './quote';
  let { reference = $bindable('') }: { reference?: string } = $props();
  let name = $state('');
  let email = $state('');
  let phone = $state('');
  let location = $state('');
  let service = $state('');
  let details = $state('');
  let draft = $state('');
  let error = $state('');
  let copyStatus = $state('');
  const message = $derived(draft ? new URL(draft).searchParams.get('body') ?? '' : '');
  async function copyMessage(): Promise<void> {
    try { await navigator.clipboard.writeText(message); copyStatus = 'Message copied. Paste it into your email app and send it yourself.'; }
    catch { copyStatus = 'Automatic copy is unavailable. Select the prepared message below and copy it.'; }
  }
  $effect(() => { reference; draft = ''; copyStatus = ''; });
  function prepare(event: SubmitEvent): void {
    event.preventDefault(); draft = ''; error = ''; copyStatus = '';
    try { draft = prepareQuote({ name, email, phone, location, service, details, reference }); }
    catch (problem) { error = problem instanceof Error ? problem.message : 'Please check your project details.'; }
  }
</script>

<form class="quote-form" onsubmit={prepare} oninput={() => { draft = ''; error = ''; copyStatus = ''; }}>
  {#if reference}<div class="quote-reference span-two"><p>Reference gallery: <strong>{reference}</strong></p><button class="quiet-button" type="button" onclick={() => (reference = '')}>Remove reference</button></div>{/if}
  <label for="quote-name">Your name<input id="quote-name" name="name" autocomplete="name" required maxlength="100" bind:value={name} /></label>
  <label for="quote-email">Email<input id="quote-email" name="email" type="email" autocomplete="email" required maxlength="254" bind:value={email} /></label>
  <label for="quote-phone">Phone (optional)<input id="quote-phone" name="phone" type="tel" autocomplete="tel" maxlength="40" bind:value={phone} /></label>
  <label for="quote-location">Project location<input id="quote-location" name="location" autocomplete="address-level2" required maxlength="160" placeholder="City or marina" bind:value={location} /></label>
  <label class="span-two" for="quote-service">Type of work<select id="quote-service" name="service" required bind:value={service}><option value="" disabled>Choose the closest fit</option>{#each services as option}<option value={option}>{option}</option>{/each}</select></label>
  <label class="span-two" for="quote-details">Tell us about the job<textarea id="quote-details" name="details" required maxlength="1500" rows="4" placeholder="Your boat, the work needed and timing" bind:value={details}></textarea></label>
  <p class="form-note span-two" id="quote-handoff-note">Prepare an email to LIDER SEA. Your email app opens in the next step; you review it, add photos and send it yourself. This website does not send or store your details.</p>
  <button class="button" type="submit" aria-describedby="quote-handoff-note">Prepare email</button>
  <div class="quote-result span-two" aria-live="polite">
    {#if error}<p role="alert">{error}</p>{/if}
    {#if draft}<p>Your email draft is ready. Nothing has been sent.</p><a class="button" href={draft}>Open email app</a><p class="form-note">If your email app does not open or loses any details, copy the prepared message and email <a href="mailto:Lidersea@gmail.com">Lidersea@gmail.com</a>, or call <a href="tel:+14109824033">410-982-4033</a>.</p><label for="quote-prepared">Prepared message<textarea id="quote-prepared" readonly rows="6" value={message}></textarea></label><button class="quiet-button" type="button" onclick={copyMessage}>Copy message</button><p role="status">{copyStatus}</p>{/if}
  </div>
</form>
