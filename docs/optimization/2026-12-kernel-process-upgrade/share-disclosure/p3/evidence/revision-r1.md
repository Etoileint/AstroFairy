# P3 v1→v2：决定端口上下文依赖修正

原62件与补1均不改。独立F-SH-P3-01中等：v1的prepare/export列trusted_read_context，而disclosure只列command+actual-user relay；正文却要求allow重新独立读grant并取得B01 clear和共享计数。最小反例是local证据Offer的新决定调用没有可用的现行上下文，不能靠旧prepare/cached/global权限补足。root发现同点疑义并向独立岗提示，独立岗有自己的接口对照/反例；不声称这个目标完全盲读。

v2仅修改决定端口与明确条件：allow必须显式取得当前有效trusted_read_context，提供独立来源reader/现行隐私判断/共享Budget与期限；实际用户relay只管原始输入/来源，不自动带权。deny/revoke可无该context，不要求重新读取源或clear。新增正文解释与链接/候选版本同步；无B01、状态/寿命、数值/范围变化。

当前结构单源转为architecture-v2/contract-candidate-v2/decision-notes-v2/traceability-v2；p4-plan未变、仍未执行。v1保留作为原发现/冻结历史，不与v2并行有效。6件补面含本修正说明和同语义B01用户决策摘要，须独立核实际diff/影响后才可称此发现闭合，不由root自判。
