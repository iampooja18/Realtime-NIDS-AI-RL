import os
import torch
import numpy as np
import torch.nn as nn

from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.utils.class_weight import compute_class_weight

from models.cnn_lstm import CNNLSTM
from utils.data_loader import get_dataloaders


# =========================
# FOCAL LOSS
# =========================
class FocalLoss(nn.Module):
    def __init__(self, alpha=1, gamma=2):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma
        self.ce = nn.CrossEntropyLoss(reduction='none')

    def forward(self, logits, targets):
        ce_loss = self.ce(logits, targets)
        pt = torch.exp(-ce_loss)

        if isinstance(self.alpha, torch.Tensor):
            at = self.alpha[targets]
        else:
            at = self.alpha

        loss = at * (1 - pt) ** self.gamma * ce_loss
        return loss.mean()


# =========================
# 🔥 REAL SEQUENCE BUILDER (IMPORTANT FIX)
# =========================
def build_sequences(X, y, seq_len=10):
    """
    Convert flat samples → real time sequences
    """
    X_seq, y_seq = [], []

    for i in range(len(X) - seq_len):
        X_seq.append(X[i:i + seq_len])
        y_seq.append(y[i + seq_len - 1])

    return torch.stack(X_seq), torch.tensor(y_seq)


# =========================
# TRAIN LOOP
# =========================
def train_model(model, train_loader, val_loader, device, epochs=30):

    # collect labels
    all_labels = []
    for _, y in train_loader:
        all_labels.extend(y.cpu().numpy())

    class_weights = compute_class_weight(
        class_weight='balanced',
        classes=np.unique(all_labels),
        y=all_labels
    )

    class_weights = torch.tensor(class_weights, dtype=torch.float32).to(device)
    print("Class Weights:", class_weights)

    criterion = FocalLoss(alpha=class_weights)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

    best_f1 = 0
    patience = 5
    trigger = 0

    os.makedirs("saved_models", exist_ok=True)

    for epoch in range(epochs):

        # ================= TRAIN =================
        model.train()
        train_loss = 0

        for X, y in train_loader:
            X, y = X.to(device), y.to(device)

            # 🔥 FIX: REAL SEQUENCES instead of repeat hack
            if X.dim() == 2:
                X, y = build_sequences(X, y, seq_len=10)
                X, y = X.to(device), y.to(device)

            optimizer.zero_grad()
            outputs = model(X)

            loss = criterion(outputs, y)
            loss.backward()
            optimizer.step()

            train_loss += loss.item()

        # ================= VALIDATION =================
        model.eval()
        all_preds, all_targets = [], []

        with torch.no_grad():
            for X, y in val_loader:
                X, y = X.to(device), y.to(device)

                if X.dim() == 2:
                    X, y = build_sequences(X, y, seq_len=10)
                    X, y = X.to(device), y.to(device)

                outputs = model(X)

                preds = torch.argmax(torch.softmax(outputs, dim=1), dim=1)

                all_preds.extend(preds.cpu().numpy())
                all_targets.extend(y.cpu().numpy())

        f1 = f1_score(all_targets, all_preds, average='macro')
        acc = np.mean(np.array(all_preds) == np.array(all_targets))

        print(f"Epoch {epoch+1}/{epochs} | Loss={train_loss:.4f} | Acc={acc:.4f} | F1={f1:.4f}")

        # ================= SAVE BEST =================
        if f1 > best_f1:
            best_f1 = f1
            trigger = 0
            torch.save(model.state_dict(), "saved_models/cnn_lstm.pt")
            print("✅ Saved best model")
        else:
            trigger += 1
            if trigger >= patience:
                print("⛔ Early stopping triggered")
                break

    print("🔥 Best F1:", best_f1)


# =========================
# TEST
# =========================
def test_model(model, test_loader, device):

    model.eval()
    preds_all, y_all = [], []

    with torch.no_grad():
        for X, y in test_loader:
            X, y = X.to(device), y.to(device)

            if X.dim() == 2:
                X, y = build_sequences(X, y, seq_len=10)
                X, y = X.to(device), y.to(device)

            outputs = model(X)

            preds = torch.argmax(torch.softmax(outputs, dim=1), dim=1)

            preds_all.extend(preds.cpu().numpy())
            y_all.extend(y.cpu().numpy())

    print("\nClassification Report")
    print(classification_report(y_all, preds_all))

    print("\nConfusion Matrix")
    print(confusion_matrix(y_all, preds_all))


# =========================
# MAIN
# =========================
def train():

    print("🚀 Starting CNN-LSTM Training...")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    print("📦 Loading dataset for CNN-LSTM...")

    train_loader, val_loader = get_dataloaders()

    sample_X, sample_y = next(iter(train_loader))
    input_features = sample_X.shape[-1]

    num_classes = len(np.unique(sample_y.cpu().numpy()))

    print(f"Detected features: {input_features}")
    print(f"Detected classes: {num_classes}")

    model = CNNLSTM(
        num_features=input_features,
        num_classes=num_classes
    ).to(device)

    train_model(model, train_loader, val_loader, device)
    test_model(model, val_loader, device)

    print("✅ CNN-LSTM Training Completed")


if __name__ == "__main__":
    train()