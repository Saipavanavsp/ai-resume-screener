import { Link } from "react-router-dom";
import { useState } from "react";
import { api } from "../api";
import { useResource } from "../hooks";

export default function Companies() {
  const companies = useResource(() => api.listCompanies(), []);
  const [industry, setIndustry] = useState("");
  const all = companies.data ?? [];
  const industries = [...new Set(all.map((c) => c.industry))].sort();
  const list = industry ? all.filter((c) => c.industry === industry) : all;

  return (
    <div className="board">
      <header className="page-head">
        <h1>Companies</h1>
        <p className="muted">{all.length} companies hiring. Open one to see its roles.</p>
      </header>

      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <label className="filter-select">
          <span className="sr-only">Industry</span>
          <select value={industry} onChange={(e) => setIndustry(e.target.value)}>
            <option value="">Any industry</option>
            {industries.map((i) => <option key={i} value={i}>{i}</option>)}
          </select>
        </label>
      </form>

      {companies.error && <p className="banner banner-error">{companies.error}</p>}
      <table className="companies">
        <thead>
          <tr>
            <th scope="col">Company</th>
            <th scope="col">Industry</th>
            <th scope="col">Headquarters</th>
            <th scope="col" className="num">People</th>
            <th scope="col" className="num">Open roles</th>
            <th scope="col">Hiring for</th>
          </tr>
        </thead>
        <tbody>
          {list.map((c) => (
            <tr key={c.id}>
              <th scope="row">
                <Link to={`/jobs?company_id=${c.id}`}>{c.name}</Link>
              </th>
              <td>{c.industry}</td>
              <td>{c.headquarters}</td>
              <td className="num">{c.employees.toLocaleString("en-IN")}</td>
              <td className="num">{c.open_roles}</td>
              <td className="muted small">{c.categories.slice(0, 3).join(", ")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
