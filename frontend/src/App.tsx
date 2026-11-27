import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import AnalysisView from './pages/AnalysisView'
import Compare from './pages/Compare'
import ComparisonView from './pages/ComparisonView'
import Dashboard from './pages/Dashboard'
import EnvironmentEditor from './pages/EnvironmentEditor'
import Environments from './pages/Environments'
import Explorer from './pages/Explorer'
import Interventions from './pages/Interventions'
import Placeholder from './pages/Placeholder'
import Results from './pages/Results'
import ScenarioEditor from './pages/ScenarioEditor'
import Scenarios from './pages/Scenarios'
import Sensitivity from './pages/Sensitivity'
import SimulationResult from './pages/SimulationResult'

const pages: [string, string, number][] = [
  ['reports', 'Reports', 8],
]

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
        {pages.map(([path, title, phase]) => (
          <Route key={path} path={path} element={<Placeholder title={title} phase={phase} />} />
        ))}
      </Route>
    </Routes>
  )
}