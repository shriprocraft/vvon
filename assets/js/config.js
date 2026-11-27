/*
 * VVON site configuration
 * ------------------------------------------------------------
 * ENQUIRY FORMS
 * The live Wix site handled form submissions inside Wix. This coded site needs
 * a form backend. Set `formEndpoint` to any service that accepts a JSON POST,
 * for example:
 *   - Web3Forms:  formEndpoint: "https://api.web3forms.com/submit",
 *                 formExtra: { access_key: "YOUR-ACCESS-KEY", subject: "New VVON enquiry" }
 *   - Formspree:  formEndpoint: "https://formspree.io/f/YOUR-FORM-ID"
 *
 * While `formEndpoint` is empty, forms still validate, then open the visitor's
 * email app with the enquiry pre-filled, addressed to `fallbackEmail`.
 */
window.VVON_CONFIG = {
  formEndpoint: "",
  formExtra: {},
  fallbackEmail: "vvondm@gmail.com"
};
