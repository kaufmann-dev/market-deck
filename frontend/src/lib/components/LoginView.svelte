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
  <img src="/preview.png" alt="The overview with a map of all tickers, colored by their return" width="1440" height="900" />
  <footer><LegalLinks /></footer>
</div>

<style>
  .login {
    display: grid;
    grid-template: 1fr auto / minmax(420px, 5fr) 7fr;
    align-items: center;
    gap: 24px clamp(32px, 5vw, 88px);
    min-height: 100svh;
    padding: clamp(24px, 4vw, 56px);
    padding-right: 0;
    overflow: hidden;
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 12px;
    font-size: 17px;
    font-weight: 650;
  }

  h1 {
    margin: 40px 0 20px;
    font-size: clamp(36px, 4.2vw, 64px);
    font-weight: 700;
    line-height: 1.04;
    letter-spacing: -0.04em;
  }

  p {
    max-width: 48ch;
    font-size: 17px;
    color: #c3d2d1;
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    margin-top: 32px;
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

  /* Runs off the right edge on wide screens. */
  img {
    width: max(100%, 900px);
    height: auto;
    border: 1px solid var(--line-strong);
  }

  @media (max-width: 960px) {
    .login {
      grid-template: auto auto 1fr / minmax(0, 1fr);
      padding-right: clamp(24px, 4vw, 56px);
    }

    img {
      width: 100%;
    }

    footer {
      align-self: end;
    }
  }
</style>
