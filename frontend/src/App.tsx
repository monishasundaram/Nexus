import { lazy } from 'react'
import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'

// Every page except the landing page is loaded only when it is first opened.
const AnalysisView = lazy(() => import('./pages/AnalysisView'))
const Compare = lazy(() => import('./pages/Compare'))
const ComparisonView = lazy(() => import('./pages/ComparisonView'))
const EnvironmentEditor = lazy(() => import('./pages/EnvironmentEditor'))
const Environments = lazy(() => import('./pages/Environments'))
const Explorer = lazy(() => import('./pages/Explorer'))
const Interventions = lazy(() => import('./pages/Interventions'))
const Reports = lazy(() => import('./pages/Reports'))
const Results = lazy(() => import('./pages/Results'))
const ScenarioEditor = lazy(() => import('./pages/ScenarioEditor'))
const Scenarios = lazy(() => import('./pages/Scenarios'))
const Sensitivity = lazy(() => import('./pages/Sensitivity'))
const SimulationResult = lazy(() => import('./pages/SimulationResult'))

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="environments" element={<Environments />} />
        <Route path="environments/:envId" element={<EnvironmentEditor />} />
        <Route path="explorer" element={<Explorer />} />
        <Route path="scenarios" element={<Scenarios />} />
        <Route path="scenarios/:scenarioId" element={<ScenarioEditor />} />
        <Route path="results" element={<Results />} />
        <Route path="results/:simId" element={<SimulationResult />} />
        <Route path="compare" element={<Compare />} />
        <Route path="compare/:cid" element={<ComparisonView />} />
        <Route path="interventions" element={<Interventions />} />
        <Route path="sensitivity" element={<Sensitivity />} />
        <Route path="sensitivity/:analysisId" element={<AnalysisView />} />
        <Route path="reports" element={<Reports />} />
      </Route>
    </Routes>
  )
}