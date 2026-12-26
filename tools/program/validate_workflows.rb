require 'yaml'
require 'json'
require 'digest'

central = 'efx-m02.yml'
legacy = {"ci-workflow-integrity.yml"=>"6ec997b08254ce23e836160caf304783f7a1ed18","efx-p0.yml"=>"b948475aae3cbc7c90979be89d4c77918458632d","pilot-candidate.yml"=>"27bb0da5a4e0d240980c88883615264faa2623bb"}
dir = '.github/workflows'
names = Dir.children(dir).grep(/\.ya?ml\z/i).sort
abort 'WORKFLOW_INVENTORY_MISMATCH' unless names == (legacy.keys + [central]).sort
ledger = JSON.parse(File.read('registers/execution/r.e.execution-ledger.register.json'))
plan = ledger.fetch('entries').reverse.find { |e| !e.dig('completion_plan','items').to_a.empty? }
active = plan.fetch('completion_plan').fetch('items').reject { |e| e['status'] == 'MERGED' }.map { |e| e.fetch('id') }
names.each do |file|
  path = File.join(dir,file)
  abort 'WORKFLOW_FILE_INVALID' unless File.file?(path) && !File.symlink?(path)
  raw = File.binread(path)
  doc = YAML.safe_load(raw, aliases: false)
  jobs = doc.fetch('jobs')
  abort 'EMPTY_WORKFLOW' unless jobs.is_a?(Hash) && !jobs.empty?
  triggers = doc['on'] || doc[true]
  if legacy.key?(file)
    oid = Digest::SHA1.hexdigest("blob #{raw.bytesize}\0" + raw)
    abort "LEGACY_CHANGED #{file}" unless oid == legacy[file] && triggers.keys == ['workflow_call']
  else
    abort 'INVALID_ENTRY' unless doc['name'] == 'EFX | M02 | Central' && triggers.keys.sort == %w[pull_request push workflow_dispatch].sort
    %w[push pull_request].each { |e| abort 'INVALID_BRANCH' unless triggers[e] == {'branches'=>['ChuchuBeleza']} }
    abort 'INVALID_PERMISSIONS' unless doc['permissions'] == {'contents'=>'read'}
    abort 'MISSING_KERNEL' unless jobs.dig('efx_010_governance','steps').to_a.any? { |s| s['run'] == 'python3 -B -m tools.efx --governance' }
    abort 'LEGACY_ROUTE_MISMATCH' unless jobs.values.filter_map { |j| j['uses'] }.sort == legacy.keys.sort.map { |n| "./.github/workflows/#{n}" }
  end
  seen = []
  jobs.each do |id,job|
    abort "INVALID_JOB #{id}" unless job.is_a?(Hash) && (job.key?('runs-on') ^ job.key?('uses'))
    deps = Array(job['needs'])
    deps.each { |d| abort "UNKNOWN_JOB_DEPENDENCY #{d}" unless jobs.key?(d) }
    next unless file == central
    number = id[/\Aefx_(\d{3})_[a-z][a-z0-9_]*\z/,1]
    abort "INVALID_JOB_ID #{id}" unless number && !seen.include?(number)
    seen << number
    exec = job['name'].to_s[/\AEFX-#{number} \| (EXEC-\d{6}) \| \S/,1]
    abort "INVALID_EXEC #{id}" unless active.include?(exec)
    abort 'WRITE_FORBIDDEN' unless job.fetch('permissions',{}).all? { |k,v| %w[contents actions].include?(k) && v == 'read' }
    abort 'MISSING_SCOPE_GUARD' if number.to_i > 30 && !deps.include?('efx_030_scope') && !deps.include?('efx_060_inventory')
    abort 'INVALID_ROOT' unless (id == 'efx_010_governance' ? deps.empty? : !deps.empty?)
    abort 'CYCLIC_OR_UNORDERED' unless deps.all? { |d| d.split('_')[1].to_i < number.to_i }
    steps = job.fetch('steps',[])
    ids = steps.map { |s| s.fetch('id') }
    abort 'DUPLICATE_STEP' unless ids == ids.uniq
    steps.each do |step|
      sid = step['id']
      abort "INVALID_STEP #{sid}" unless sid.match?(/\Aefx_#{number}_\d{3}\z/) && step['name'].to_s.start_with?(sid.upcase.tr('_','-') + ' | ')
      abort 'UNPINNED_ACTION' if step['uses'] && !step['uses'].match?(/@[0-9a-f]{40}\z/)
    end
  end
end
puts "EFX workflow policy v1.0.0 verified: #{central}"
