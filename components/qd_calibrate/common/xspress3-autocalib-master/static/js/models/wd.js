define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'name',
    	isSelected: false,
    	urlRoot: '/server/wds',
  	})	

})