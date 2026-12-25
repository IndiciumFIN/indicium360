require 'yaml'
Dir.glob(".github/workflows/*.{yml,yaml}").sort.each do |path|
  doc = YAML.safe_load(File.read(path), aliases: true)
  abort("INVALID_WORKFLOW: #{path}") unless doc.is_a?(Hash) && doc["jobs"].is_a?(Hash) && !doc["jobs"].empty?
  doc["jobs"].each do |id, job|
    abort("INVALID_JOB: #{path}:#{id}") unless job.is_a?(Hash) && (job.key?("runs-on") || job.key?("uses"))
    Array(job["needs"]).each do |dep|
      abort("UNKNOWN_JOB_DEPENDENCY: #{path}:#{id}:#{dep}") unless doc["jobs"].key?(dep)
    end
  end
end
