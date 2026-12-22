<script lang="ts">
  import { ArrowRight } from "@lucide/svelte";
  import { auth } from "../stores/auth.svelte";
  import LegalLinks from "./LegalLinks.svelte";
  import Logo from "./Logo.svelte";

  let busy = $state(false);
  let error = $state("");

  async function openDemo() {
    busy = true;
    error = "";
    try {
      await auth.loginAsDemo();
    } catch (e) {
      error = e instanceof Error ? e.message : String(e);
    } finally {
      busy = false;
    }
  }
</script>

<svelte:head><title>Market Deck: compare stocks, funds, and commodities</title></svelte:head>

<div class="login">
  <main>
    <div class="brand"><Logo size={30} /> Market Deck</div>
    <h1>See what is moving, and compare it fairly.</h1>
    <p>
      Watchlists of stocks, funds, and commodities from around the world, all converted into one
      currency and ranked from one day to twelve months.
    </p>
    <div class="actions">
      <button class="button primary" onclick={openDemo} disabled={busy}>
        {busy ? "Opening…" : "Open the demo"} <ArrowRight class="icon" aria-hidden="true" />
      </button>
      <a class="button" href="/api/auth/login">Admin sign-in</a>
    </div>
    <div class="error" role="alert">{error}</div>
  </main>
  <footer><LegalLinks /></footer>
</div>

<style>
  .login {
    display: grid;
    grid-template-rows: 1fr auto;
    justify-items: center;
    gap: 32px;
    min-height: 100svh;
    padding: 32px 24px;
  }

  main {
    display: grid;
    align-content: center;
    justify-items: center;
    max-width: 860px;
    text-align: center;
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 18px;
    font-weight: 650;
  }

  h1 {
    margin: 36px 0 22px;
    font-size: clamp(38px, 6vw, 76px);
    font-weight: 700;
    line-height: 1.02;
    letter-spacing: -0.045em;
  }

  p {
    max-width: 54ch;
    font-size: clamp(16px, 1.4vw, 18px);
    color: #c3d2d1;
    text-wrap: balance;
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 12px;
    margin-top: 36px;
  }

  .actions .button {
    min-height: 48px;
    padding: 0 22px;
    font-size: 15px;
  }

  .error {
    min-height: 24px;
    margin-top: 12px;
    color: var(--down);
  }
</style>
