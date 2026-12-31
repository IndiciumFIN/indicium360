require 'yaml'
require 'json'
require 'digest'
require 'net/http'

# EXEC-000094. Approval for a naming manifest never authorizes publishing.
module OwnerApproval
  OWNER = 226369191
  REPO = 'IndiciumFIN/indicium360'
  ANCHOR = '5ea50d5531b25a03826e74ff103aa11e1dff400b'
  def self.decision(comments, digest)
    rows = comments.select do |c|
      c['commit_id'] == ANCHOR && c['path'].nil? &&
        c.dig('user','id') == OWNER && c.dig('user','login') == 'IndiciumFIN' &&
        c.dig('user','type') == 'User' && !c['performed_via_github_app'] &&
        ["EFX APPROVE NAMES #{digest}", "EFX REVOKE NAMES #{digest}"].include?(c['body'])
    end
    latest = rows.max_by { |c| c.fetch('id') }
    latest && latest['body'] == "EFX APPROVE NAMES #{digest}" && latest['id']
  end

  def self.authorize(digest)
    abort 'APPROVAL_CONTEXT_REQUIRED' unless ENV['GITHUB_ACTIONS'] == 'true' && ENV['GITHUB_REPOSITORY'] == REPO
    token = ENV.fetch('EFX_APPROVAL_TOKEN','')
    abort 'APPROVAL_TOKEN_MISSING' if token.empty?
    rows = []
    1.upto(20) do |page|
      uri = URI("https://api.github.com/repos/#{REPO}/commits/#{ANCHOR}/comments?per_page=100&page=#{page}")
      request = Net::HTTP::Get.new(uri)
      request['Authorization'] = "Bearer #{token}"
      request['Accept'] = 'application/vnd.github+json'
      response = Net::HTTP.start(uri.host,443,use_ssl:true,open_timeout:5,read_timeout:10) { |http| http.request(request) }
      abort 'APPROVAL_API_UNAVAILABLE' unless response.code == '200'
      batch = JSON.parse(response.body)
      abort 'INVALID_COMMENT_LIST' unless batch.is_a?(Array)
      rows.concat(batch)
      if batch.length < 100
        id = decision(rows,digest)
        abort 'OWNER_APPROVAL_REQUIRED' unless id
        puts "GitHub owner approval #{id} for #{digest}"
        return
      end
    end
    abort 'INCOMPLETE_APPROVAL_HISTORY'
  end
end

return unless __FILE__ == $PROGRAM_NAME
central = 'efx-m02.yml'
legacy = {"ci-workflow-integrity.yml"=>"1e0c2eca5a9244d19e4b5282b9ccaaa0ffa4b012","efx-p0.yml"=>"7caa24964359e298ee511ab726b538a786728ef0","pilot-candidate.yml"=>"a548652cef7242e727a50a6bceeee4f939b6cd0a"}
dir = '.github/workflows'
names = Dir.children(dir).grep(/\.ya?ml\z/i).sort
abort 'WORKFLOW_INVENTORY_MISMATCH' unless names == (legacy.keys + [central]).sort
ledger = JSON.parse(File.read('registers/execution/r.e.execution-ledger.register.json'))
plan = ledger.fetch('entries').reverse.find { |e| !e.dig('completion_plan','items').to_a.empty? }
active = plan.fetch('completion_plan').fetch('items').reject { |e| e['status'] == 'MERGED' }.map { |e| e.fetch('id') }
seen, emitted, received, manifest, next_steps = [], {}, [], [], {}
suffix = '${{ github.run_id }}_${{ github.run_attempt }}'
cache = 'WF_01_JOB_010_exec_000067_cache_001_checkpoints_${{ github.sha }}_'
caches = 0
pilot_jobs = YAML.safe_load(File.read(File.join(dir, 'pilot-candidate.yml')), aliases: false).fetch('jobs')
pilot_sequence = %w[
  WF_01_JOB_012_artifact_validation
  WF_01_JOB_013_preliminary_audit
  WF_01_JOB_014_register_integrity
  WF_01_JOB_015_execution_batch
  WF_01_JOB_016_register_preparation
]
pilot_sequence.each_cons(2) do |previous, current|
  abort 'PILOT_JOB_SEQUENCE_MISMATCH' unless Array(pilot_jobs.fetch(current)['needs']).include?(previous)
end
names.each do |file|
  path = File.join(dir,file)
  abort 'WORKFLOW_FILE_INVALID' unless File.file?(path) && !File.symlink?(path)
  raw = File.binread(path)
  YAML.parse(raw).each do |node|
    next unless node.is_a?(Psych::Nodes::Mapping)
    keys = node.children.each_slice(2).map { |key,_| key.value }
    abort 'DUPLICATE_YAML_KEY' unless keys.uniq == keys
  end
  doc = YAML.safe_load(raw, aliases: false)
  jobs = doc.fetch('jobs')
  abort 'EMPTY_WORKFLOW' unless jobs.is_a?(Hash) && !jobs.empty?
  triggers = doc['on'] || doc[true]
  manifest << [file,doc.fetch('name')]
  abort 'INVALID_PERMISSIONS' unless doc['permissions'] == {'contents'=>'read'}
  if legacy.key?(file)
    oid = Digest::SHA1.hexdigest("blob #{raw.bytesize}\0" + raw)
    abort "LEGACY_CHANGED #{file}" unless oid == legacy[file] && triggers.keys == ['workflow_call']
  else
    abort 'INVALID_ENTRY' unless doc['name'] == 'WF-01-Central' && triggers.keys.sort == %w[pull_request push workflow_dispatch].sort
    %w[push pull_request].each { |e| abort 'INVALID_BRANCH' unless triggers[e] == {'branches'=>['ChuchuBeleza']} }
    abort 'MISSING_KERNEL' unless jobs.dig('WF_01_JOB_001_governance_validation','steps').to_a.any? { |s| s['run'] == 'python3 -B -m tools.efx --governance' }
    abort 'LEGACY_ROUTE_MISMATCH' unless jobs.values.filter_map { |j| j['uses'] }.sort == legacy.keys.sort.map { |n| "./.github/workflows/#{n}" }
  end
  previous = 0
  jobs.each do |id,job|
    abort "INVALID_JOB #{id}" unless job.is_a?(Hash) && (job.key?('runs-on') ^ job.key?('uses'))
    number, slug = id.scan(/\AWF_01_JOB_((?!000)\d{3})_([a-z][a-z0-9]*(?:_[a-z0-9]+)*)\z/).first
    abort "INVALID_JOB_ID #{id}" unless number && !seen.include?(number.to_i) && number.to_i > previous
    previous = number.to_i
    seen << previous
    execution = job['name'].to_s[/\AJOB_#{number}-EXEC_(\d{6})_#{slug}\z/,1]
    abort "INVALID_EXEC #{id}" unless execution && active.include?("EXEC-#{execution}")
    manifest << [file, job.fetch('name')]
    deps = Array(job['needs'])
    deps.each { |d| abort "UNKNOWN_JOB_DEPENDENCY #{d}" unless jobs.key?(d) }
    abort 'WRITE_FORBIDDEN' unless job.fetch('permissions',{}).all? { |k,v| %w[contents actions administration].include?(k) && v == 'read' }
    if file == central
      if previous == 1
        abort 'RULESET_READ_PERMISSION_MISSING' unless job.fetch('permissions',{}) == {
          'contents'=>'read',
          'administration'=>'read'
        }
      end
      if previous.between?(2, 8)
        predecessor = jobs.keys.find { |key| key.start_with?(format('WF_01_JOB_%03d_', previous - 1)) }
        abort "MISSING_PREDECESSOR #{id}" unless predecessor && deps.include?(predecessor)
      end
      if previous.between?(4, 8) && previous != 7
        condition = "(github.ref == 'refs/heads/ChuchuBeleza' || (github.event_name == 'pull_request' && github.base_ref == 'ChuchuBeleza')) && needs.WF_01_JOB_003_operational_scope.outputs.eligible == 'true'"
        abort 'SCOPE_CONDITION_REQUIRED' unless job['if'] == condition && deps.include?('WF_01_JOB_003_operational_scope')
      end
      if previous == 7
        abort 'EVIDENCE_WITHOUT_INVENTORY' unless deps.include?('WF_01_JOB_006_repository_reconciliation') &&
          job['if'] == '${{ !cancelled() && needs.WF_01_JOB_006_repository_reconciliation.result != \'skipped\' }}'
      end
      if previous == 3
        abort 'MISSING_SCOPE_BINDING' unless job.dig('outputs','eligible') == '${{ steps.JOB_003_exec_000067_act_040.outputs.eligible }}' &&
          job.fetch('steps').any? { |s| s['id'] == 'JOB_003_exec_000067_act_040' && s['run'] == 'python3 -B -m tools.efx --check-scope' }
      end
      abort 'FAILURE_SUPPRESSION' if job['continue-on-error'] || job.fetch('steps',[]).any? { |s| s['continue-on-error'] }
      if previous == 8
        publish = job.fetch('steps').find { |s| s['id'] == 'JOB_008_exec_000091_act_040' }
        abort 'WRITEBACK_NOT_DISABLED' unless publish && publish['if'] == '${{ false }}'
      end
      if previous == 17
        abort 'REQUIRED_CHECK_NOT_GATED' unless job['name'] == 'JOB_017-EXEC_000094_required_check' &&
          job['if'] == 'always()' && deps == (1..8).map { |number| jobs.keys.find { |key| key.start_with?(format('WF_01_JOB_%03d_', number)) } }
      end
      if previous == 18
        required = jobs.keys.find { |key| key.start_with?('WF_01_JOB_017_') }
        abort 'REGISTER_PR_NOT_GATED' unless job['name'] == 'JOB_018-EXEC_000097_register_pr' &&
          job['if'] == "github.event_name == 'push' && github.ref == 'refs/heads/ChuchuBeleza' && needs.WF_01_JOB_003_operational_scope.outputs.eligible == 'true' && needs.WF_01_JOB_008_register_transaction.outputs.has_changes == 'true'" &&
          required && deps == %w[WF_01_JOB_003_operational_scope WF_01_JOB_006_repository_reconciliation WF_01_JOB_008_register_transaction WF_01_JOB_017_required_check]
        steps = job.fetch('steps')
        checkout = steps.find { |step| step['id'] == 'JOB_018_exec_000097_act_010' }
        verify = steps.find { |step| step['id'] == 'JOB_018_exec_000097_act_030' }
        token = steps.find { |step| step['id'] == 'JOB_018_exec_000097_act_040' }
        pull_request = steps.find { |step| step['id'] == 'JOB_018_exec_000097_act_050' }
        abort 'REGISTER_PR_CHECKOUT_INVALID' unless checkout && checkout.dig('with','ref') == '${{ github.sha }}' &&
          checkout.dig('with','persist-credentials') == false
        verification_script = verify && verify['run'].to_s
        abort 'REGISTER_PR_PROOF_IDENTITY_INVALID' unless verification_script &&
          verification_script.include?("proof.get('run_id') != os.environ['GITHUB_RUN_ID']") &&
          verification_script.include?("proof.get('run_attempt') != os.environ['GITHUB_RUN_ATTEMPT']")
        token_inputs = token && token.fetch('with',{})
        expected_token_inputs = {
          'app-id'=>'${{ secrets.EFX_REGISTER_APP_ID }}',
          'private-key'=>'${{ secrets.EFX_REGISTER_APP_PRIVATE_KEY }}',
          'owner'=>'IndiciumFIN',
          'repositories'=>'indicium360',
          'permission-contents'=>'write',
          'permission-pull-requests'=>'write'
        }
        abort 'REGISTER_APP_SCOPE_INVALID' unless token_inputs == expected_token_inputs
        pull_request_inputs = pull_request && pull_request.fetch('with',{})
        allowed_paths = %w[
          planning/p.m.master-plan.plan.json
          registers/work-status/r.w.artifact-work-status.register.json
          registers/r.r.register-reconciliation.register.json
          audit/au.r.control-reuse-assessment.report.json
        ]
        abort 'REGISTER_PR_SCOPE_INVALID' unless pull_request_inputs &&
          pull_request_inputs['token'] == '${{ steps.JOB_018_exec_000097_act_040.outputs.token }}' &&
          pull_request_inputs['branch'] == 'automation/efx-register-reconciliation' &&
          pull_request_inputs['base'] == 'ChuchuBeleza' &&
          pull_request_inputs['add-paths'].split == allowed_paths &&
          pull_request_inputs['reviewers'] == 'IndiciumFIN'
        actions = steps.filter_map { |step| step['uses'] }
        abort 'REGISTER_PR_ACTIONS_MISSING' unless actions.include?('actions/create-github-app-token@fee1f7d63c2ff003460e3d139729b119787bc349') &&
          actions.include?('peter-evans/create-pull-request@22a9089034f40e5a961c8808d113e2c98fb63676')
      end
      if previous == 19
        abort 'RULESET_ARCHIVE_PR_NOT_GATED' unless job['name'] == 'JOB_019-EXEC_000094_ruleset_archive_pr' &&
          job['if'] == "${{ always() && !cancelled() && github.event_name == 'push' && github.ref == 'refs/heads/ChuchuBeleza' }}" &&
          deps == ['WF_01_JOB_018_register_pr']
        steps = job.fetch('steps')
        archive = steps.find { |step| step['id'] == 'JOB_019_exec_000094_act_020' }
        token = steps.find { |step| step['id'] == 'JOB_019_exec_000094_act_030' }
        pull_request = steps.find { |step| step['id'] == 'JOB_019_exec_000094_act_040' }
        abort 'RULESET_ARCHIVE_GENERATOR_INVALID' unless archive &&
          archive['run'] == 'python3 -B -m tools.program.archive_rulesets'
        expected_token_inputs = {
          'app-id'=>'${{ secrets.EFX_REGISTER_APP_ID }}',
          'private-key'=>'${{ secrets.EFX_REGISTER_APP_PRIVATE_KEY }}',
          'owner'=>'IndiciumFIN',
          'repositories'=>'indicium360',
          'permission-contents'=>'write',
          'permission-pull-requests'=>'write'
        }
        abort 'RULESET_ARCHIVE_APP_SCOPE_INVALID' unless token &&
          token['if'] == "steps.JOB_019_exec_000094_act_020.outputs.has_changes == 'true'" &&
          token.fetch('with',{}) == expected_token_inputs
        pr_inputs = pull_request && pull_request.fetch('with',{})
        abort 'RULESET_ARCHIVE_PR_SCOPE_INVALID' unless pull_request &&
          pull_request['if'] == "steps.JOB_019_exec_000094_act_020.outputs.has_changes == 'true'" &&
          pull_request['uses'] == 'peter-evans/create-pull-request@22a9089034f40e5a961c8808d113e2c98fb63676' &&
          pr_inputs['token'] == '${{ steps.JOB_019_exec_000094_act_030.outputs.token }}' &&
          pr_inputs['add-paths'] == '.github/rulesets/archive/**' &&
          pr_inputs['branch'] == 'automation/efx-ruleset-archive' &&
          pr_inputs['base'] == 'ChuchuBeleza' &&
          pr_inputs['reviewers'] == 'IndiciumFIN'
      end
      abort 'MISSING_SCOPE_GUARD' if previous > 3 && previous != 19 &&
        (deps & %w[WF_01_JOB_003_operational_scope WF_01_JOB_006_repository_reconciliation]).empty?
      abort 'INVALID_ROOT' unless (previous == 1 ? deps.empty? : !deps.empty?)
    end
    abort 'CYCLIC_OR_UNORDERED' unless deps.all? { |d| d.split('_')[3].to_i < previous }
    steps = job.fetch('steps',[])
    abort 'EMPTY_JOB' if !job.key?('uses') && steps.empty?
    prefix = "JOB_#{number}_exec_#{execution}"
    steps.each_with_index do |step,index|
      sid = "#{prefix}_act_%03d" % ((index+1)*10)
      label = step.fetch('name')
      abort "EXPECTED_STEP #{sid}" unless index < 99 && step.fetch('id') == sid && label.match?(/\A#{sid} - [A-Za-z0-9][A-Za-z0-9_. (),\/-]*\z/)
      manifest << [file,label]
      action = step['uses']
      next unless action
      abort 'UNPINNED_ACTION' unless action.match?(/@[0-9a-f]{40}\z/)
      kind = action.split('@').first
      config = step.fetch('with',{})
      case kind
      when 'actions/upload-artifact','actions/download-artifact'
        package = config.fetch('name')
        abort 'INVALID_ARTIFACT_SELECTOR' if config.key?('pattern') || config.key?('artifact-ids')
        manifest << [file,'name',package]
        if kind == 'actions/upload-artifact'
          seq = package[/\AWF_01_#{prefix}_art_((?!000)\d{3})_[a-z][a-z0-9_]*_#{Regexp.escape(suffix)}\z/,1]
          abort 'INVALID_ARTIFACT_ID' unless seq && !emitted.key?(seq.to_i)
          emitted[seq.to_i] = package
        else
          received << package
        end
      when 'actions/cache'
        caches += 1
        abort 'INVALID_CACHE' unless config['key'] == cache + suffix && config['restore-keys'] == cache
        %w[key restore-keys].each { |k| manifest << [file,k,config[k]] }
      end
    end
    next_steps[number] = steps.size < 99 ? '%03d' % ((steps.size+1)*10) : 'FULL' unless steps.empty?
  end
end
abort 'JOB_SEQUENCE_GAP' unless seen.sort == (1..seen.size).to_a
abort 'ARTIFACT_SEQUENCE_GAP' unless emitted.keys.sort == (1..emitted.size).to_a
abort 'MISSING_PRODUCER' unless (received - emitted.values).empty?
abort 'CACHE_COUNT' unless caches == 1
ruleset = JSON.parse(File.read('.github/rulesets/EFX-RS-006-OPERATIONAL-PROTECTION.json'))
rules = ruleset.fetch('rules')
required_check = rules.find { |rule| rule['type'] == 'required_status_checks' }
review_rule = rules.find { |rule| rule['type'] == 'pull_request' }
operational_ruleset = JSON.parse(File.read('.github/rulesets/EFX-RS-005-OPERATIONAL-WRITE-ALLOWED.json'))
operational_rules = operational_ruleset.fetch('rules')
operational_review = operational_rules.find { |rule| rule['type'] == 'pull_request' }
abort 'RULESET_SCOPE_INVALID' unless ruleset['name'] == 'EFX-RS-006-OPERATIONAL-PROTECTION' &&
  ruleset['target'] == 'branch' && ruleset['enforcement'] == 'active' &&
  ruleset['bypass_actors'] == [] &&
  ruleset.dig('conditions','ref_name','include') == ['refs/heads/ChuchuBeleza'] &&
  ruleset.dig('conditions','ref_name','exclude') == []
abort 'RULESET_REQUIRED_CHECK_INVALID' unless required_check &&
  required_check.dig('parameters','strict_required_status_checks_policy') == true &&
  required_check.dig('parameters','required_status_checks') == [{'context'=>'JOB_017-EXEC_000094_required_check'}]
abort 'RULESET_REVIEW_INVALID' unless review_rule &&
  review_rule.dig('parameters','required_approving_review_count') == 1 &&
  rules.map { |rule| rule['type'] }.include?('deletion') &&
  rules.map { |rule| rule['type'] }.include?('non_fast_forward')
abort 'OPERATIONAL_RULESET_SCOPE_INVALID' unless operational_ruleset['name'] == 'EFX-RS-005-OPERATIONAL-WRITE-ALLOWED' &&
  operational_ruleset['target'] == 'branch' && operational_ruleset['enforcement'] == 'active' &&
  operational_ruleset['bypass_actors'] == [] &&
  operational_ruleset.dig('conditions','ref_name','include') == ['~ALL'] &&
  operational_ruleset.dig('conditions','ref_name','exclude') == ['refs/heads/main','refs/heads/ChuchuBeleza']
abort 'OPERATIONAL_RULESET_REVIEW_INVALID' unless operational_review &&
  operational_review.dig('parameters','required_approving_review_count') == 1 &&
  !operational_rules.any? { |rule| rule['type'] == 'required_status_checks' } &&
  operational_rules.map { |rule| rule['type'] }.include?('deletion') &&
  operational_rules.map { |rule| rule['type'] }.include?('non_fast_forward')
baseline = JSON.parse(<<~'APPROVED')
[
["ci-workflow-integrity.yml","WF-01-Workflow-Integrity"],
["ci-workflow-integrity.yml","JOB_009-EXEC_000094_workflow_structure"],
["ci-workflow-integrity.yml","JOB_009_exec_000094_act_010 - actions/checkout"],
["ci-workflow-integrity.yml","JOB_009_exec_000094_act_020 - Validate workflow structure"],
["efx-m02.yml","WF-01-Central"],
["efx-m02.yml","JOB_001-EXEC_000094_governance_validation"],
["efx-m02.yml","JOB_001_exec_000094_act_010 - actions/checkout"],
["efx-m02.yml","JOB_001_exec_000094_act_020 - Validate kernel policy and EXEC bindings"],
["efx-m02.yml","JOB_001_exec_000094_act_030 - Test governance and engine"],
["efx-m02.yml","JOB_002-EXEC_000094_workflow_integrity"],
["efx-m02.yml","JOB_003-EXEC_000067_operational_scope"],
["efx-m02.yml","JOB_003_exec_000067_act_010 - actions/checkout"],
["efx-m02.yml","JOB_003_exec_000067_act_020 - Fetch registered projection inputs"],
["efx-m02.yml","JOB_003_exec_000067_act_030 - Test repository controls"],
["efx-m02.yml","JOB_003_exec_000067_act_040 - Check operational scope"],
["efx-m02.yml","JOB_004-EXEC_000067_execution_orchestration"],
["efx-m02.yml","JOB_005-EXEC_000047_pilot_validation"],
["efx-m02.yml","JOB_006-EXEC_000069_repository_reconciliation"],
["efx-m02.yml","JOB_006_exec_000069_act_010 - actions/checkout"],
["efx-m02.yml","JOB_006_exec_000069_act_020 - Validate workflow structure before expensive execution"],
["efx-m02.yml","JOB_006_exec_000069_act_030 - Plan incremental impact in shadow mode"],
["efx-m02.yml","JOB_006_exec_000069_act_040 - Validate automation engines with regression tests"],
["efx-m02.yml","JOB_006_exec_000069_act_050 - Audit repository branches and artifact integrity"],
["efx-m02.yml","JOB_006_exec_000069_act_060 - Reconcile all branches against candidate and preserve raw diffs"],
["efx-m02.yml","JOB_006_exec_000069_act_070 - Execute program controls and completion diagnostics"],
["efx-m02.yml","JOB_006_exec_000069_act_080 - Execute central EFX controls and verify checkpoint replay"],
["efx-m02.yml","JOB_006_exec_000069_act_090 - Publish execution metrics and control summary"],
["efx-m02.yml","JOB_006_exec_000069_act_100 - Evidence manifest"],
["efx-m02.yml","JOB_006_exec_000069_act_110 - Verify evidence manifest"],
["efx-m02.yml","JOB_006_exec_000069_act_120 - Preserve evidence and backup"],
["efx-m02.yml","name","WF_01_JOB_006_exec_000069_art_001_evidence_${{ github.run_id }}_${{ github.run_attempt }}"],
["efx-m02.yml","JOB_007-EXEC_000082_evidence_certification"],
["efx-m02.yml","JOB_007_exec_000082_act_010 - actions/download-artifact"],
["efx-m02.yml","name","WF_01_JOB_006_exec_000069_art_001_evidence_${{ github.run_id }}_${{ github.run_attempt }}"],
["efx-m02.yml","JOB_007_exec_000082_act_020 - Verify stored evidence and exact inventory"],
["efx-m02.yml","JOB_008-EXEC_000091_register_transaction"],
["efx-m02.yml","JOB_008_exec_000091_act_010 - actions/checkout"],
["efx-m02.yml","JOB_008_exec_000091_act_020 - actions/download-artifact"],
["efx-m02.yml","name","WF_01_JOB_006_exec_000069_art_001_evidence_${{ github.run_id }}_${{ github.run_attempt }}"],
["efx-m02.yml","JOB_008_exec_000091_act_030 - Prepare atomic Git candidate without publication"],
["efx-m02.yml","JOB_008_exec_000091_act_040 - Keep direct publication disabled"],
["efx-m02.yml","JOB_008_exec_000091_act_050 - Record candidate handoff explicitly"],
["efx-m02.yml","JOB_008_exec_000091_act_060 - Record failed transaction"],
["efx-m02.yml","JOB_008_exec_000091_act_070 - Preserve transaction proof"],
["efx-m02.yml","name","WF_01_JOB_008_exec_000091_art_002_transaction_${{ github.run_id }}_${{ github.run_attempt }}"],
["efx-m02.yml","JOB_017-EXEC_000094_required_check"],
["efx-m02.yml","JOB_017_exec_000094_act_010 - Require all preceding jobs in order"],
["efx-m02.yml","JOB_018-EXEC_000097_register_pr"],
["efx-m02.yml","JOB_018_exec_000097_act_010 - actions/checkout"],
["efx-m02.yml","JOB_018_exec_000097_act_020 - actions/download-artifact"],
["efx-m02.yml","JOB_018_exec_000097_act_030 - Verify and stage exact candidate files"],
["efx-m02.yml","JOB_018_exec_000097_act_040 - Mint least-privilege GitHub App token"],
["efx-m02.yml","JOB_018_exec_000097_act_050 - Open or update human-review register PR"],
["efx-m02.yml","JOB_019-EXEC_000094_ruleset_archive_pr"],
["efx-m02.yml","JOB_019_exec_000094_act_010 - actions/checkout"],
["efx-m02.yml","JOB_019_exec_000094_act_020 - Prepare verified historical ruleset archive"],
["efx-m02.yml","JOB_019_exec_000094_act_030 - Mint least-privilege GitHub App token"],
["efx-m02.yml","JOB_019_exec_000094_act_040 - Open or update archive review PR"],
["efx-p0.yml","WF-01-Execution-Orchestration"],
["efx-p0.yml","JOB_010-EXEC_000067_execution_checkpoints"],
["efx-p0.yml","JOB_010_exec_000067_act_010 - actions/checkout"],
["efx-p0.yml","JOB_010_exec_000067_act_020 - actions/cache"],
["efx-p0.yml","key","WF_01_JOB_010_exec_000067_cache_001_checkpoints_${{ github.sha }}_${{ github.run_id }}_${{ github.run_attempt }}"],
["efx-p0.yml","restore-keys","WF_01_JOB_010_exec_000067_cache_001_checkpoints_${{ github.sha }}_"],
["efx-p0.yml","JOB_010_exec_000067_act_030 - Tests"],
["efx-p0.yml","JOB_010_exec_000067_act_040 - Run controls, then replay from checkpoints"],
["efx-p0.yml","JOB_010_exec_000067_act_050 - Draft missing artefacts (HOLD_REVIEW)"],
["efx-p0.yml","JOB_010_exec_000067_act_060 - actions/upload-artifact"],
["efx-p0.yml","name","WF_01_JOB_010_exec_000067_art_003_hold_review_${{ github.run_id }}_${{ github.run_attempt }}"],
["efx-p0.yml","JOB_010_exec_000067_act_070 - actions/upload-artifact"],
["efx-p0.yml","name","WF_01_JOB_010_exec_000067_art_004_p0_${{ github.run_id }}_${{ github.run_attempt }}"],
["efx-p0.yml","JOB_011-EXEC_000067_execution_reproducibility"],
["efx-p0.yml","JOB_011_exec_000067_act_010 - actions/checkout"],
["efx-p0.yml","JOB_011_exec_000067_act_020 - actions/download-artifact"],
["efx-p0.yml","name","WF_01_JOB_010_exec_000067_art_004_p0_${{ github.run_id }}_${{ github.run_attempt }}"],
["efx-p0.yml","JOB_011_exec_000067_act_030 - Verify hashes, then reproduce results without checkpoints"],
["pilot-candidate.yml","WF-01-Pilot-Validation"],
["pilot-candidate.yml","JOB_012-EXEC_000047_artifact_validation"],
["pilot-candidate.yml","JOB_012_exec_000047_act_010 - actions/checkout"],
["pilot-candidate.yml","JOB_012_exec_000047_act_020 - actions/setup-python"],
["pilot-candidate.yml","JOB_012_exec_000047_act_030 - Validate object contracts"],
["pilot-candidate.yml","JOB_012_exec_000047_act_040 - Validate metamodel"],
["pilot-candidate.yml","JOB_012_exec_000047_act_050 - Run register tests"],
["pilot-candidate.yml","JOB_013-EXEC_000047_preliminary_audit"],
["pilot-candidate.yml","JOB_013_exec_000047_act_010 - actions/checkout"],
["pilot-candidate.yml","JOB_013_exec_000047_act_020 - actions/setup-python"],
["pilot-candidate.yml","JOB_013_exec_000047_act_030 - Verify identity and existing controls"],
["pilot-candidate.yml","JOB_013_exec_000047_act_040 - actions/upload-artifact"],
["pilot-candidate.yml","name","WF_01_JOB_013_exec_000047_art_005_preliminary_audit_${{ github.run_id }}_${{ github.run_attempt }}"],
["pilot-candidate.yml","JOB_014-EXEC_000047_register_integrity"],
["pilot-candidate.yml","JOB_014_exec_000047_act_010 - actions/checkout"],
["pilot-candidate.yml","JOB_014_exec_000047_act_020 - actions/setup-python"],
["pilot-candidate.yml","JOB_014_exec_000047_act_030 - Verify preliminary stage identity"],
["pilot-candidate.yml","JOB_014_exec_000047_act_040 - actions/download-artifact"],
["pilot-candidate.yml","name","WF_01_JOB_013_exec_000047_art_005_preliminary_audit_${{ github.run_id }}_${{ github.run_attempt }}"],
["pilot-candidate.yml","JOB_014_exec_000047_act_050 - Verify preliminary evidence"],
["pilot-candidate.yml","JOB_014_exec_000047_act_060 - Validate registers"],
["pilot-candidate.yml","JOB_014_exec_000047_act_070 - Validate historical transitions"],
["pilot-candidate.yml","JOB_014_exec_000047_act_080 - Validate inventory checkpoints"],
["pilot-candidate.yml","JOB_014_exec_000047_act_090 - Validate lab activity mapping"],
["pilot-candidate.yml","JOB_015-EXEC_000067_execution_batch"],
["pilot-candidate.yml","JOB_015_exec_000067_act_010 - actions/checkout"],
["pilot-candidate.yml","JOB_015_exec_000067_act_020 - actions/setup-python"],
["pilot-candidate.yml","JOB_015_exec_000067_act_030 - Run execution controls"],
["pilot-candidate.yml","JOB_015_exec_000067_act_040 - Preserve diagnostics on failure"],
["pilot-candidate.yml","name","WF_01_JOB_015_exec_000067_art_006_execution_batch_${{ github.run_id }}_${{ github.run_attempt }}"],
["pilot-candidate.yml","JOB_016-EXEC_000091_register_preparation"],
["pilot-candidate.yml","JOB_016_exec_000091_act_010 - actions/checkout"],
["pilot-candidate.yml","JOB_016_exec_000091_act_020 - actions/download-artifact"],
["pilot-candidate.yml","name","WF_01_JOB_015_exec_000067_art_006_execution_batch_${{ github.run_id }}_${{ github.run_attempt }}"],
["pilot-candidate.yml","JOB_016_exec_000091_act_030 - Verify proposal and preserve publication gate"]
]
APPROVED
digest = Digest::SHA256.hexdigest(JSON.generate([OwnerApproval::REPO, 'WF-01-Central', manifest]))
puts "Names SHA256 #{digest}"
puts "Suggested only: JOB_%03d art_%03d next_act=#{next_steps.sort.to_h}" % [seen.size+1,emitted.size+1]
normalized_manifest = manifest.uniq.sort
normalized_baseline = baseline.uniq.sort
if normalized_manifest != normalized_baseline
  puts JSON.generate({removed: baseline - manifest, proposed: manifest - baseline})
  puts "Owner review required at https://github.com/#{OwnerApproval::REPO}/commit/#{OwnerApproval::ANCHOR}"
  puts "EFX APPROVE NAMES #{digest}"
  OwnerApproval.authorize(digest)
end
puts "EFX workflow policy v1.2.0 verified: #{central} jobs=#{seen.size} steps=#{manifest.count { |r| r[1].include?('_act_') }} packages=#{emitted.size}"
