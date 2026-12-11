"""Fine-tune the existing causal GRU; selection only controls checkpoint choice."""
import copy
import numpy as np
from scipy.special import softmax
from .model_b_models import CausalGRUClassifier,_torch_network
from .schema import LABELS

def adapt_gru(base,samples,y,weights,selection,score,epochs=22):
    import torch
    from torch import nn
    torch.set_num_threads(4);torch.manual_seed(20261211);rng=np.random.default_rng(20261211)
    candidate=copy.deepcopy(base);candidate._network_=None
    values,lengths=candidate._padded(samples);vvalues,vlengths=candidate._padded(selection)
    targets=np.array([LABELS.index(k) for k in y],dtype=np.int64);weights=np.array(weights,dtype=np.float32)
    net=_torch_network(base.hidden_size,base.dropout);net.load_state_dict({k:torch.from_numpy(v.copy()) for k,v in base.weights_.items()})
    optimizer=torch.optim.AdamW(net.parameters(),lr=.0003,weight_decay=1e-4)
    counts=np.bincount(targets,minlength=3);criterion=nn.CrossEntropyLoss(weight=torch.tensor(len(y)/(3*counts),dtype=torch.float32),reduction='none')
    best=None;best_state=None;stale=0;curve=[]
    for epoch in range(epochs+1):
        loss_sum=0.
        if epoch:
            net.train()
            for ids in np.array_split(rng.permutation(len(y)),max(1,int(np.ceil(len(y)/128)))):
                optimizer.zero_grad(set_to_none=True)
                pred=net(torch.from_numpy(values[ids]),torch.from_numpy(lengths[ids]));w=torch.from_numpy(weights[ids]);loss=(criterion(pred,torch.from_numpy(targets[ids]))*w).sum()/w.sum()
                loss.backward();nn.utils.clip_grad_norm_(net.parameters(),1.);optimizer.step();loss_sum+=float(loss.detach())
        probs=softmax(candidate._infer(net,vvalues,vlengths),axis=1);rank,stats=score(probs,list(candidate.classes_))
        curve.append({'epoch':epoch,'loss_sum':loss_sum,**stats});print('language GRU',curve[-1],flush=True)
        if best is None or rank>best:best=rank;best_state=copy.deepcopy(net.state_dict());candidate.best_epoch_=epoch;stale=0
        else:stale+=1
        if stale>=7:break
    candidate.weights_={k:v.cpu().numpy().copy() for k,v in best_state.items()};candidate._network_=None;candidate.training_curve_=curve
    return candidate
