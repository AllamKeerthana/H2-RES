%% ============================================================
%  DDPG Agent for H2-RES RL Scheduling (Continuous actions)
%  MATLAB R2025b Compatible
% ============================================================

%% 1) Observation Spec
obsInfo = rlNumericSpec([5 1], ...
    'LowerLimit',[0;0;0;0;0], ...
    'UpperLimit',[1;1;1;1;1]);
obsInfo.Name = "observation";

%% 2) Action Spec
actInfo = rlNumericSpec([3 1], ...
    'LowerLimit',[-500; 0; 0], ...
    'UpperLimit',[ 500; 3000; 300]);
actInfo.Name = "action";

%% 3) Actor Network (unchanged)
actorLayers = [
    featureInputLayer(5,"Name","observation")
    fullyConnectedLayer(128,"Name","actor_fc1")
    reluLayer("Name","actor_relu1")
    fullyConnectedLayer(128,"Name","actor_fc2")
    reluLayer("Name","actor_relu2")
    fullyConnectedLayer(3,"Name","actor_fc3")
    tanhLayer("Name","actor_tanh")
];
actorNet = layerGraph(actorLayers);

actor = rlContinuousDeterministicActor( ...
    actorNet, obsInfo, actInfo, ...
    "ObservationInputNames","observation");

%% 4) ✅ CORRECTED Critic Network (Q(s,a))

% ----- State path -----
statePath = [
    featureInputLayer(5,"Name","observation")
    fullyConnectedLayer(128,"Name","state_fc1")
    reluLayer("Name","state_relu1")
];

% ----- Action path -----
actionPath = [
    featureInputLayer(3,"Name","action")
    fullyConnectedLayer(128,"Name","action_fc1")
];

% ----- Common path -----
commonPath = [
    additionLayer(2,"Name","add")
    reluLayer("Name","common_relu")
    fullyConnectedLayer(1,"Name","QValue")   % <-- SINGLE scalar output
];

criticNet = layerGraph;
criticNet = addLayers(criticNet,statePath);
criticNet = addLayers(criticNet,actionPath);
criticNet = addLayers(criticNet,commonPath);

criticNet = connectLayers(criticNet,"state_relu1","add/in1");
criticNet = connectLayers(criticNet,"action_fc1","add/in2");

critic = rlQValueFunction( ...
    criticNet, obsInfo, actInfo, ...
    "ObservationInputNames","observation", ...
    "ActionInputNames","action");

%% 5) DDPG Agent Options
agentOpts = rlDDPGAgentOptions;
agentOpts.SampleTime = 3600;
agentOpts.DiscountFactor = 0.995;
agentOpts.MiniBatchSize = 128;
agentOpts.ExperienceBufferLength = 1e6;

% ---- FIX OU NOISE STABILITY ----
agentOpts.NoiseOptions.MeanAttractionConstant = 1e-4;   % VERY IMPORTANT
agentOpts.NoiseOptions.Variance = [ ...
    100^2;    % Battery
    300^2;    % Electrolyzer
    50^2 ];   % Fuel cell

agentOpts.NoiseOptions.VarianceDecayRate = 1e-6;


%% 6) Create Agent
agentObj = rlDDPGAgent(actor, critic, agentOpts);

disp("✅ DDPG agent created successfully");
