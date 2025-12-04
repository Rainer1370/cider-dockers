define(['backbone', 'models/wd', 'utils/kvcollection'], function(Backbone, WD, KVCollection) {
    
  	return Backbone.Collection.extend(_.extend({}, {
		model: WD,
		url: '/server/wds',

		keyAttribute: 'name',
		valueAttribute: 'name',

		initialize: function() {
			this.on('change:isSelected', this.onSelectedChanged, this);
		},

		onSelectedChanged: function(model) {
			this.each(function(model) {
		  		if (model.get('isSelected') === true && !model._changing) {
		      		model.set({isSelected: false})
		  		}
			})
			this.trigger('selected:change')
		}
		
  	}, KVCollection))

})