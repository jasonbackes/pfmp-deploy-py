import { useEffect, useState } from 'react'
import { io } from 'socket.io-client'
import './App.css'

const socket = io()

const STEPS = [
  'environment',
  'eps_project',
  'installer',
  'mvms',
  'pfmp',
  'additional_vms',
]

function App() {
  const [view, setView] = useState('wizard')
  const [currentStep, setCurrentStep] = useState(0)
  const [status, setStatus] = useState(null)
  const [jobs, setJobs] = useState([])
  const [logs, setLogs] = useState('')

  const [env, setEnv] = useState('vmware')
  const [analytics, setAnalytics] = useState(true)
  const [dnsNtpVerify, setDnsNtpVerify] = useState(true)
  const [epsProject, setEpsProject] = useState('PR-12345678')
  const [domain, setDomain] = useState('')
  const [primaryDns, setPrimaryDns] = useState('')
  const [secondaryDns, setSecondaryDns] = useState('')
  const [ntp, setNtp] = useState('')

  const [hypervisorHost, setHypervisorHost] = useState('')
  const [hypervisorUsername, setHypervisorUsername] = useState('')
  const [hypervisorPassword, setHypervisorPassword] = useState('')
  const [hypervisorDatacenter, setHypervisorDatacenter] = useState('')
  const [hypervisorCluster, setHypervisorCluster] = useState('')
  const [hypervisorDatastore, setHypervisorDatastore] = useState('')

  const [installerName, setInstallerName] = useState('pfmp-installer')
  const [installerHostname, setInstallerHostname] = useState('')
  const [installerIp, setInstallerIp] = useState('')
  const [installerMask, setInstallerMask] = useState('255.255.255.0')
  const [installerGw, setInstallerGw] = useState('')
  const [installerImage, setInstallerImage] = useState('')
  const [installerPassword, setInstallerPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)

  const [mvms, setMvms] = useState([
    { name: 'mvm-1', hostname: '', mgmtIp: '', gw: '', data1: '', data2: '', clusterHost: '' },
    { name: 'mvm-2', hostname: '', mgmtIp: '', gw: '', data1: '', data2: '', clusterHost: '' },
    { name: 'mvm-3', hostname: '', mgmtIp: '', gw: '', data1: '', data2: '', clusterHost: '' },
  ])

  const [pfmpFqdn, setPfmpFqdn] = useState('')
  const [pfmpFirstMgmt, setPfmpFirstMgmt] = useState('')
  const [pfmpMgmtIps, setPfmpMgmtIps] = useState('')
  const [pfmpData1Ips, setPfmpData1Ips] = useState('')
  const [pfmpData2Ips, setPfmpData2Ips] = useState('')

  const [additionalType, setAdditionalType] = useState('jump_server')
  const [additionalName, setAdditionalName] = useState('')

  useEffect(() => {
    socket.on('state', data => {
      setJobs(data.jobs || [])
    })
    return () => {
      socket.off('state')
    }
  }, [])

  useEffect(() => {
    const interval = setInterval(() => {
      if (view === 'jobs') refreshJobs()
      if (view === 'logs') refreshLogs()
    }, 3000)
    return () => clearInterval(interval)
  }, [view])

  const showStatus = (type, message) => {
    setStatus({ type, message })
    setTimeout(() => setStatus(null), 6000)
  }

  const buildConfig = () => {
    return {
      environment: env,
      global_settings: {
        analytics_enabled: analytics,
        dns_ntp_verification_enabled: dnsNtpVerify,
        eps_project_id: epsProject,
        domain: domain,
        primary_dns: primaryDns,
        secondary_dns: secondaryDns,
        ntp: ntp,
      },
      hypervisor: {
        host: hypervisorHost,
        username: hypervisorUsername,
        password: hypervisorPassword,
        datacenter: hypervisorDatacenter,
        cluster: hypervisorCluster,
        datastore: hypervisorDatastore,
      },
      installer: {
        name: installerName,
        hostname: installerHostname,
        management: {
          ip_address: installerIp,
          subnet_mask: installerMask,
          gateway: installerGw,
        },
        image_path: installerImage,
        root_password: installerPassword,
      },
      mvms: mvms.map((m, i) => ({
        name: m.name || `mvm-${i + 1}`,
        hostname: m.hostname,
        management: { ip_address: m.mgmtIp, subnet_mask: '255.255.255.0', gateway: m.gw },
        data1: { ip_address: m.data1 },
        data2: { ip_address: m.data2 },
        management_cluster_host: m.clusterHost || '',
      })),
      pfmp: {
        production_fqdn: pfmpFqdn,
        first_mgmt_ip: pfmpFirstMgmt,
        flex_node_mgmt_ips: pfmpMgmtIps.split(',').map(s => s.trim()).filter(Boolean),
        flex_data1_ips: pfmpData1Ips.split(',').map(s => s.trim()).filter(Boolean),
        flex_data2_ips: pfmpData2Ips.split(',').map(s => s.trim()).filter(Boolean),
      },
      additional_vms: [
        { vm_type: additionalType, name: additionalName },
      ],
    }
  }

  const postConfig = async () => {
    const res = await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(buildConfig()),
    })
    const data = await res.json()
    if (!res.ok) showStatus('error', data.error || 'Config update failed')
    return res.ok
  }

  const validateConfig = async () => {
    await postConfig()
    const res = await fetch('/api/validate', { method: 'POST' })
    const data = await res.json()
    if (data.valid) {
      showStatus('success', 'Configuration valid. ' + (data.warnings.length ? 'Warnings: ' + data.warnings.join('; ') : ''))
    } else {
      showStatus('error', 'Errors: ' + data.errors.join('; ') + (data.warnings.length ? ' Warnings: ' + data.warnings.join('; ') : ''))
    }
  }

  const deployStep = async () => {
    await postConfig()
    const step = STEPS[currentStep]
    const extra = step === 'additional_vms' ? { vm_type: additionalType } : {}
    const res = await fetch(`/api/steps/${step}/deploy`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(extra),
    })
    const data = await res.json()
    if (res.ok) {
      showStatus('success', `Deploy job started: ${data.job_id}`)
      setView('jobs')
      refreshJobs()
    } else {
      showStatus('error', data.error || 'Deploy failed')
    }
  }

  const saveConfig = async () => {
    await postConfig()
    const res = await fetch('/api/save', { method: 'POST' })
    const data = await res.json()
    if (res.ok) showStatus('success', `Saved config: ${data.path}`)
    else showStatus('error', data.error || 'Save failed')
  }

  const unlockAll = async () => {
    const res = await fetch('/api/unlock', { method: 'POST' })
    if (res.ok) showStatus('success', 'All steps unlocked')
  }

  const clearJobs = async () => {
    const res = await fetch('/api/jobs/clear', { method: 'POST' })
    if (res.ok) showStatus('success', 'All jobs cleared')
    refreshJobs()
  }

  const refreshJobs = async () => {
    const res = await fetch('/api/jobs')
    const data = await res.json()
    setJobs(data)
  }

  const refreshLogs = async () => {
    const res = await fetch('/api/logs')
    const data = await res.json()
    setLogs(data.log || 'No log data yet.')
  }

  const runPrecheck = async () => {
    await postConfig()
    const res = await fetch('/api/precheck', { method: 'POST' })
    const data = await res.json()
    if (data.ok) {
      showStatus('success', 'Pre-checks passed. ' + (data.warnings.length ? 'Warnings: ' + data.warnings.join('; ') : ''))
    } else {
      showStatus('error', 'Pre-check errors: ' + data.errors.join('; ') + (data.warnings.length ? ' Warnings: ' + data.warnings.join('; ') : ''))
    }
  }

  const updateMvm = (idx, field, value) => {
    setMvms(prev => {
      const next = [...prev]
      next[idx] = { ...next[idx], [field]: value }
      return next
    })
  }

  const renderStep = () => {
    switch (STEPS[currentStep]) {
      case 'environment':
        return (
          <div>
            <h2>Step 1: Select Environment</h2>
            <label>Deployment environment</label>
            <select value={env} onChange={e => setEnv(e.target.value)}>
              <option value="vmware">VMware vSphere</option>
              <option value="kvm">KVM / PowerFlex Management Cluster</option>
              <option value="nutanix">Nutanix AHV</option>
              <option value="openshift">OpenShift Virtualization</option>
              <option value="demo">Demo (no real infrastructure)</option>
            </select>
            <label className="checkbox"><input type="checkbox" checked={analytics} onChange={e => setAnalytics(e.target.checked)} /> Enable analytics</label>
            <label className="checkbox"><input type="checkbox" checked={dnsNtpVerify} onChange={e => setDnsNtpVerify(e.target.checked)} /> DNS/NTP verification</label>
            {env !== 'demo' && (
              <>
                <h3>Hypervisor Connection</h3>
                <label>Host</label>
                <input type="text" value={hypervisorHost} onChange={e => setHypervisorHost(e.target.value)} placeholder="vcenter.example.com" />
                <label>Username</label>
                <input type="text" value={hypervisorUsername} onChange={e => setHypervisorUsername(e.target.value)} />
                <label>Password</label>
                <input type="password" value={hypervisorPassword} onChange={e => setHypervisorPassword(e.target.value)} />
                {env === 'vmware' && (
                  <>
                    <label>Datacenter</label>
                    <input type="text" value={hypervisorDatacenter} onChange={e => setHypervisorDatacenter(e.target.value)} />
                    <label>Cluster</label>
                    <input type="text" value={hypervisorCluster} onChange={e => setHypervisorCluster(e.target.value)} />
                    <label>Datastore</label>
                    <input type="text" value={hypervisorDatastore} onChange={e => setHypervisorDatastore(e.target.value)} />
                  </>
                )}
              </>
            )}
          </div>
        )
      case 'eps_project':
        return (
          <div>
            <h2>Step 2: EPS Project ID</h2>
            <label>EPS Project ID</label>
            <input type="text" value={epsProject} onChange={e => setEpsProject(e.target.value)} />
            <label>Domain</label>
            <input type="text" value={domain} onChange={e => setDomain(e.target.value)} placeholder="example.com" />
            <label>Primary DNS</label>
            <input type="text" value={primaryDns} onChange={e => setPrimaryDns(e.target.value)} placeholder="10.0.0.10" />
            <label>Secondary DNS</label>
            <input type="text" value={secondaryDns} onChange={e => setSecondaryDns(e.target.value)} placeholder="10.0.0.11" />
            <label>NTP</label>
            <input type="text" value={ntp} onChange={e => setNtp(e.target.value)} placeholder="10.0.0.20" />
          </div>
        )
      case 'installer':
        return (
          <div>
            <h2>Step 3: Installer VM</h2>
            <label>VM Name</label>
            <input type="text" value={installerName} onChange={e => setInstallerName(e.target.value)} />
            <label>Hostname / FQDN</label>
            <input type="text" value={installerHostname} onChange={e => setInstallerHostname(e.target.value)} placeholder="installer.example.com" />
            <label>Management IP</label>
            <input type="text" value={installerIp} onChange={e => setInstallerIp(e.target.value)} placeholder="10.0.0.100" />
            <label>Subnet Mask</label>
            <input type="text" value={installerMask} onChange={e => setInstallerMask(e.target.value)} />
            <label>Gateway</label>
            <input type="text" value={installerGw} onChange={e => setInstallerGw(e.target.value)} placeholder="10.0.0.1" />
            <label>Image Path</label>
            <input type="text" value={installerImage} onChange={e => setInstallerImage(e.target.value)} placeholder="C:\path\to\installer.ova" />
            <label>Root Password</label>
            <input type={showPassword ? 'text' : 'password'} value={installerPassword} onChange={e => setInstallerPassword(e.target.value)} />
            <label className="checkbox"><input type="checkbox" checked={showPassword} onChange={e => setShowPassword(e.target.checked)} /> Show password</label>
            <button className="btn btn-secondary" style={{ marginTop: '0.75rem' }} onClick={async () => {
              const res = await fetch('/api/password-check', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ password: installerPassword, username: installerName, host: installerHostname }),
              })
              const data = await res.json()
              if (data.ok) showStatus('success', 'Password meets SLES policy')
              else showStatus('error', 'Password violations: ' + data.violations.join('; '))
            }}>Check Password</button>
            <button className="btn btn-secondary" style={{ marginTop: '0.5rem' }} onClick={async () => {
              await postConfig()
              const res = await fetch('/api/transfer-installer-image', { method: 'POST' })
              const data = await res.json()
              if (data.ok) showStatus('success', `Image transfer started: ${data.job_id}`)
              else showStatus('error', data.error || 'Image transfer failed')
            }}>Transfer Image</button>
            <button className="btn btn-secondary" style={{ marginTop: '0.5rem' }} onClick={async () => {
              await postConfig()
              const res = await fetch('/api/eps-stage', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ eps_path: 'save_files/eps.json' }) })
              const data = await res.json()
              if (data.ok) showStatus('success', `EPS stage started: ${data.job_id}`)
              else showStatus('error', data.error || 'EPS stage failed')
            }}>Stage EPS</button>
            <button className="btn btn-secondary" style={{ marginTop: '0.5rem' }} onClick={async () => {
              await postConfig()
              const res = await fetch('/api/run-installer', { method: 'POST' })
              const data = await res.json()
              if (data.ok) showStatus('success', `Run installer started: ${data.job_id}`)
              else showStatus('error', data.error || 'Run installer failed')
            }}>Run Installer</button>
          </div>
        )
      case 'mvms':
        return (
          <div>
            <h2>Step 4: MVMs</h2>
            {mvms.map((mvm, i) => (
              <div key={i} className="card" style={{ marginBottom: '1rem' }}>
                <h3>MVM {i + 1}</h3>
                <label>VM Name</label>
                <input type="text" value={mvm.name} onChange={e => updateMvm(i, 'name', e.target.value)} />
                <label>Hostname</label>
                <input type="text" value={mvm.hostname} onChange={e => updateMvm(i, 'hostname', e.target.value)} />
                <label>Management IP</label>
                <input type="text" value={mvm.mgmtIp} onChange={e => updateMvm(i, 'mgmtIp', e.target.value)} />
                <label>Gateway</label>
                <input type="text" value={mvm.gw} onChange={e => updateMvm(i, 'gw', e.target.value)} />
                <label>Data 1 IP</label>
                <input type="text" value={mvm.data1} onChange={e => updateMvm(i, 'data1', e.target.value)} />
                <label>Data 2 IP</label>
                <input type="text" value={mvm.data2} onChange={e => updateMvm(i, 'data2', e.target.value)} />
                {env === 'kvm' && (
                  <>
                    <label>Management Cluster Host</label>
                    <input type="text" value={mvm.clusterHost} onChange={e => updateMvm(i, 'clusterHost', e.target.value)} placeholder="PowerFlex management cluster host" />
                  </>
                )}
              </div>
            ))}
          </div>
        )
      case 'pfmp':
        return (
          <div>
            <h2>Step 5: PFMP</h2>
            <label>Production FQDN</label>
            <input type="text" value={pfmpFqdn} onChange={e => setPfmpFqdn(e.target.value)} placeholder="pfmp.example.com" />
            <label>First MGMT IP</label>
            <input type="text" value={pfmpFirstMgmt} onChange={e => setPfmpFirstMgmt(e.target.value)} placeholder="10.0.0.150" />
            <label>Management IP Range (5 contiguous, comma-separated)</label>
            <input type="text" value={pfmpMgmtIps} onChange={e => setPfmpMgmtIps(e.target.value)} placeholder="10.0.0.150,...,10.0.0.154" />
            <label>Data 1 IP Range</label>
            <input type="text" value={pfmpData1Ips} onChange={e => setPfmpData1Ips(e.target.value)} placeholder="10.0.1.150,...,10.0.1.154" />
            <label>Data 2 IP Range</label>
            <input type="text" value={pfmpData2Ips} onChange={e => setPfmpData2Ips(e.target.value)} placeholder="10.0.2.150,...,10.0.2.154" />
          </div>
        )
      case 'additional_vms':
        return (
          <div>
            <h2>Step 6: Additional VMs</h2>
            <label>VM Type</label>
            <select value={additionalType} onChange={e => setAdditionalType(e.target.value)}>
              <option value="jump_server">Jump Server</option>
              {env === 'kvm' && <option value="cloudlink">CloudLink (KVM only)</option>}
              <option value="scg">SCG</option>
              <option value="policy_manager">Policy Manager</option>
            </select>
            <label>VM Name</label>
            <input type="text" value={additionalName} onChange={e => setAdditionalName(e.target.value)} placeholder="jump-server" />
          </div>
        )
      default:
        return null
    }
  }

  return (
    <>
      <header className="dell-header">
        <div className="logo">PFMP Deploy</div>
        <nav className="main-nav">
          <button className={view === 'wizard' ? 'active' : ''} onClick={() => setView('wizard')}>Wizard</button>
          <button className={view === 'jobs' ? 'active' : ''} onClick={() => { setView('jobs'); refreshJobs() }}>Jobs</button>
          <button className={view === 'logs' ? 'active' : ''} onClick={() => { setView('logs'); refreshLogs() }}>Logs</button>
          <button className={view === 'help' ? 'active' : ''} onClick={() => setView('help')}>Help</button>
        </nav>
      </header>

      <main className="container">
        {view === 'wizard' && (
          <section className="card">
            <h1>PowerFlex Management Platform Deployment</h1>
            <p className="subtitle">Configure and deploy Installer VM, MVMs, and PFMP.</p>

            <div className="stepper">
              {STEPS.map((step, i) => (
                <div key={step} className={`step ${i === currentStep ? 'active' : ''}`} onClick={() => setCurrentStep(i)}>
                  {i + 1}. {step.replace('_', ' ')}
                </div>
              ))}
            </div>

            <div className="step-content">
              {renderStep()}
            </div>

            <div className="actions">
              <button className="btn btn-secondary" disabled={currentStep === 0} onClick={() => setCurrentStep(currentStep - 1)}>Previous</button>
              {currentStep < STEPS.length - 1 && <button className="btn btn-primary" onClick={() => setCurrentStep(currentStep + 1)}>Next</button>}
              {currentStep === STEPS.length - 1 && <button className="btn btn-primary" onClick={deployStep}>Deploy</button>}
              <button className="btn btn-secondary" onClick={validateConfig}>Validate</button>
              <button className="btn btn-secondary" onClick={runPrecheck}>Pre-check</button>
              <button className="btn btn-secondary" onClick={saveConfig}>Save Config</button>
              <button className="btn btn-secondary" onClick={async () => {
                const filename = prompt('Enter save file name (in save_files/):')
                if (!filename) return
                const res = await fetch('/api/load', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ filename }) })
                const data = await res.json()
                if (res.ok) showStatus('success', 'Config loaded')
                else showStatus('error', data.error || 'Load failed')
              }}>Load Config</button>
              <button className="btn btn-secondary" onClick={unlockAll}>Unlock All Steps</button>
              <button className="btn btn-secondary" onClick={async () => {
                const res = await fetch('/api/remove-kvm-config', { method: 'POST' })
                const data = await res.json()
                if (data.ok) showStatus('success', 'Remove KVM Config started')
                else showStatus('error', data.error || 'Remove KVM Config failed')
              }}>Remove KVM Config</button>
              <button className="btn btn-secondary" onClick={clearJobs}>Clear Jobs</button>
            </div>

            {status && <div className={`status ${status.type}`}>{status.message}</div>}
          </section>
        )}

        {view === 'jobs' && (
          <section className="card">
            <h2>Jobs</h2>
            {jobs.length === 0 && <p>No jobs yet.</p>}
            {jobs.map(job => (
              <div key={job.id} className="job-item">
                <strong>{job.name}</strong> <span>({job.id})</span><br />
                Status: {job.status} {job.message ? '— ' + job.message : ''}
                <button className="btn btn-secondary" style={{ marginTop: '0.5rem' }} onClick={async () => {
                  const res = await fetch(`/api/jobs/${job.id}/logs`)
                  const data = await res.json()
                  alert(data.log.join('\n') || 'No log entries yet')
                }}>View Log</button>
              </div>
            ))}
          </section>
        )}

        {view === 'logs' && (
          <section className="card">
            <h2>Application Log</h2>
            <pre className="log-viewer">{logs}</pre>
          </section>
        )}

        {view === 'help' && (
          <section className="card">
            <h2>Help & Troubleshooting</h2>
            <p>The PFMP Deployment Wizard guides users through the installation of PFMP and its associated virtual machine resources. Use the <strong>Configure</strong> phase to enter settings and the <strong>Deploy</strong> phase to start a job.</p>
            <h3>Quick tips</h3>
            <ul>
              <li>Gather the Network IP and Hostname Planning worksheet before starting.</li>
              <li>Select the correct environment (VMware, KVM, Nutanix AHV, OpenShift, or Demo).</li>
              <li>Five contiguous IPs are required for each PFMP range (Management, Data 1, Data 2).</li>
              <li>Use <strong>Pre-check</strong> to validate inputs before deploying.</li>
              <li>Use <strong>Unlock All Steps</strong> to change a completed step.</li>
              <li>Use <strong>Remove KVM Configuration</strong> to clean up a failed KVM deployment.</li>
            </ul>
            <h3>Troubleshooting</h3>
            <ul>
              <li><strong>VMware:</strong> Revert to manual deployment for the Installer, MVMs, and installation script if the wizard fails.</li>
              <li><strong>KVM:</strong> Use Remove KVM Configuration, fix the network/bridge setup, and retry.</li>
              <li>Check the <strong>Jobs</strong> and <strong>Logs</strong> views for failure details.</li>
              <li>Contact Dell Support for additional assistance.</li>
            </ul>
          </section>
        )}
      </main>

      <footer className="dell-footer">
        <p>Dell Technologies &bull; PFMP Deploy Python Recreation</p>
      </footer>
    </>
  )
}

export default App
