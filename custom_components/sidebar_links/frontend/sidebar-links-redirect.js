// Sidebar panel that immediately navigates to the path in its config.
class SidebarLinksRedirect extends HTMLElement {
  set panel(info) {
    this._target = info.config.target;
    if (this.isConnected) {
      this._navigate();
    }
  }

  connectedCallback() {
    if (this._target) {
      this._navigate();
    }
  }

  _navigate() {
    history.replaceState(null, "", this._target);
    this.dispatchEvent(
      new CustomEvent("location-changed", {
        bubbles: true,
        composed: true,
        detail: { replace: true },
      }),
    );
  }
}

customElements.define("sidebar-links-redirect", SidebarLinksRedirect);
