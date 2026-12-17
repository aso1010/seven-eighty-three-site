/* Native form delivery and a local workspace brief for INDEX 783-TCC-2026. */
(() => {
  const form = document.getElementById('compilation-intake');
  if (!form) return;
  const fields = [...form.querySelectorAll('input:not([type="hidden"]), select, textarea')];
  const tier = form.elements.namedItem('Selected Tier');
  const status = form.querySelector('[role="status"]');
  const exportButton = form.querySelector('[data-export-brief]');
  const allowedTiers = ['01', '02', '03', '04'];
  const requested = new URLSearchParams(location.search).get('tier');
  if (allowedTiers.includes(requested)) tier.value = requested;
  for (const field of fields) {
    field.addEventListener('input', () => field.setCustomValidity(''));
    field.addEventListener('change', () => field.setCustomValidity(''));
  }
  for (const link of document.querySelectorAll('[data-compilation-tier]')) {
    link.addEventListener('click', () => {
      const value = link.dataset.compilationTier;
      if (!allowedTiers.includes(value)) return;
      tier.value = value;
      tier.setCustomValidity('');
      status.textContent = `Tier ${value} selected for your brief.`;
    });
  }
  const valid = () => {
    for (const field of fields) {
      field.setCustomValidity(field.value.trim() ? '' : 'Complete this required field.');
    }
    return form.reportValidity();
  };
  const brief = () => ({
    document_id: '783-TCC-2026',
    service: 'Turnkey Company Compilation',
    foundry: 'Seven Eighty Three',
    principal_architect: 'Argelys Samuel Oriach',
    holding: 'Angel Ventures',
    contact: 'hello@seveneightythree.com',
    parameters: Object.fromEntries(fields.map(field => [field.name, field.value.trim()]))
  });
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!valid()) return;
    const record = brief();
    const body = [record.document_id, record.service, ...fields.map(field => `${field.name}:\n${field.value.trim()}`)].join('\n\n');
    const subject = `783-TCC-2026 | Tier ${tier.value} | ${form.elements.namedItem('Organization / Entity').value.trim()}`;
    const uri = `mailto:${record.contact}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
    window.open(uri, '_blank', 'noopener');
    status.textContent = 'Continue in your email app to send the brief. Your fields stay available here for editing and JSON export.';
  });
  exportButton.addEventListener('click', () => {
    if (!valid()) return;
    const url = URL.createObjectURL(new Blob([JSON.stringify(brief(), null, 2) + '\n'], {type: 'application/json'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = '783-TCC-2026-brief.json';
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    status.textContent = 'JSON brief exported to your downloads.';
  });
  exportButton.hidden = false;
})();
