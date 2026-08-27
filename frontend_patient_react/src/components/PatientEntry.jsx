import React, { useState } from 'react';

export default function PatientEntry({ language, patient, setPatient, onNext }) {
  const [isExisting, setIsExisting] = useState(false);
  const [patientIdInput, setPatientIdInput] = useState('');
  const [name, setName] = useState(patient?.name || '');
  const [age, setAge] = useState(patient?.age || '');
  const [gender, setGender] = useState(patient?.gender || 'male');
  const [phone, setPhone] = useState(patient?.phone || '');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const labels = {
    ta: {
      title: "நோயாளி விவரங்கள் பதிவு",
      sub: "புதிய பதிவு அல்லது现有 அடையாள எண் உள்ளீடு",
      newBtn: "புதிய நோயாளி பதிவு",
      existingBtn: "ஏற்கனவே உள்ள ID மூலம் உள்நுழைக",
      name: "முழு பெயர் (Full Name)",
      age: "வயது (Age)",
      gender: "பாலினம் (Gender)",
      male: "ஆண் (Male)",
      female: "பெண் (Female)",
      other: "மற்றவை (Other)",
      phone: "கைபேசி எண் (Phone Number)",
      idInput: "நோயாளி அடையாள எண் (Patient ID)",
      submitNew: "பதிவு செய்க ➔",
      submitExisting: "தேடுக ➔",
    },
    en: {
      title: "Patient Registration & Identification",
      sub: "Enter your details to create a new health record or look up your Patient ID",
      newBtn: "New Registration",
      existingBtn: "Existing Patient ID",
      name: "Full Name",
      age: "Age (Years)",
      gender: "Gender",
      male: "Male",
      female: "Female",
      other: "Other",
      phone: "Phone Number",
      idInput: "Enter Patient ID",
      submitNew: "Register & Continue ➔",
      submitExisting: "Lookup Patient ➔",
    },
    hi: {
      title: "मरीज़ पंजीकरण और पहचान",
      sub: "नया रिकॉर्ड बनाने के लिए अपना विवरण दर्ज करें",
      newBtn: "नया पंजीकरण",
      existingBtn: "मौजूदा मरीज़ आईडी",
      name: "पूरा नाम",
      age: "आयु (वर्ष)",
      gender: "लिंग",
      male: "पुरुष",
      female: "महिला",
      other: "अन्य",
      phone: "फ़ोन नंबर",
      idInput: "मरीज़ आईडी दर्ज करें",
      submitNew: "पंजीकरण करें ➔",
      submitExisting: "खोजें ➔",
    }
  };

  const l = labels[language] || labels.ta;

  const handleNewRegistration = async (e) => {
    e.preventDefault();
    if (!name || !age || !phone) {
      setError(language === 'ta' ? "அனைத்து விவரங்களையும் நிரப்பவும்" : "Please fill in all required fields.");
      return;
    }

    setLoading(true);
    setError('');

    try {
      const res = await fetch('/patients/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name,
          age: parseInt(age, 10),
          gender,
          phone,
          language_pref: language
        })
      });

      if (!res.ok) {
        throw new Error('Registration failed');
      }

      const data = await res.json();
      setPatient(data);
      onNext();
    } catch (err) {
      setError(language === 'ta' ? "பதிவு செய்வதில் பிழை ஏற்பட்டது. மீண்டும் முயற்சிக்கவும்." : "Registration failed. Please check backend API.");
    } finally {
      setLoading(false);
    }
  };

  const handleExistingLookup = async (e) => {
    e.preventDefault();
    if (!patientIdInput) {
      setError(language === 'ta' ? "நோயாளி ID ஐ உள்ளிடவும்" : "Please enter Patient ID");
      return;
    }

    setLoading(true);
    setError('');

    try {
      const res = await fetch(`/patients/${patientIdInput}`);
      if (!res.ok) {
        throw new Error('Patient not found');
      }
      const data = await res.json();
      setPatient(data);
      onNext();
    } catch (err) {
      setError(language === 'ta' ? "அடையாள எண் காணப்படவில்லை" : "Patient ID not found. Please register as new patient.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto py-8 px-4">
      <div className="bg-white rounded-2xl shadow-xl border border-slate-200 p-6 md:p-8">
        <h2 className="text-2xl font-extrabold text-tngov-darkblue mb-1 text-center">
          {l.title}
        </h2>
        <p className="text-slate-600 text-sm text-center mb-6 font-medium">
          {l.sub}
        </p>

        {/* Toggle Mode Buttons */}
        <div className="flex bg-slate-100 p-1.5 rounded-xl mb-6 border border-slate-200">
          <button
            type="button"
            onClick={() => setIsExisting(false)}
            className={`flex-1 py-3 text-sm font-bold rounded-lg transition-all ${
              !isExisting ? 'bg-tngov-blue text-white shadow' : 'text-slate-600 hover:text-tngov-blue'
            }`}
          >
            {l.newBtn}
          </button>
          <button
            type="button"
            onClick={() => setIsExisting(true)}
            className={`flex-1 py-3 text-sm font-bold rounded-lg transition-all ${
              isExisting ? 'bg-tngov-blue text-white shadow' : 'text-slate-600 hover:text-tngov-blue'
            }`}
          >
            {l.existingBtn}
          </button>
        </div>

        {error && (
          <div className="mb-4 p-3 bg-red-100 border border-red-300 text-red-800 rounded-lg text-sm font-bold">
            ⚠️ {error}
          </div>
        )}

        {!isExisting ? (
          <form onSubmit={handleNewRegistration} className="space-y-4">
            <div>
              <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.name}</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g. K. Muthu"
                className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-lg"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.age}</label>
                <input
                  type="number"
                  required
                  min="1"
                  max="120"
                  value={age}
                  onChange={(e) => setAge(e.target.value)}
                  placeholder="e.g. 45"
                  className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-lg"
                />
              </div>

              <div>
                <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.gender}</label>
                <select
                  value={gender}
                  onChange={(e) => setGender(e.target.value)}
                  className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-lg bg-white"
                >
                  <option value="male">{l.male}</option>
                  <option value="female">{l.female}</option>
                  <option value="other">{l.other}</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.phone}</label>
              <input
                type="tel"
                required
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="e.g. 9876543210"
                className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-lg"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-4 bg-tngov-green hover:bg-green-700 text-white font-extrabold text-lg rounded-xl shadow-lg mt-4 min-h-[52px]"
            >
              {loading ? "பதிவு செய்யப்படுகிறது..." : l.submitNew}
            </button>
          </form>
        ) : (
          <form onSubmit={handleExistingLookup} className="space-y-4 py-4">
            <div>
              <label className="block text-sm font-bold text-tngov-darkblue mb-1">{l.idInput}</label>
              <input
                type="number"
                required
                value={patientIdInput}
                onChange={(e) => setPatientIdInput(e.target.value)}
                placeholder="e.g. 1"
                className="w-full px-4 py-3 rounded-lg border-2 border-slate-300 focus:border-tngov-blue text-xl font-bold text-center"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-4 bg-tngov-blue hover:bg-tngov-darkblue text-white font-extrabold text-lg rounded-xl shadow-lg min-h-[52px]"
            >
              {loading ? "தேடப்படுகிறது..." : l.submitExisting}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
